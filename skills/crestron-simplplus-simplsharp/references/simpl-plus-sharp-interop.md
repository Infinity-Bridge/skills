# SIMPL+ ↔ SIMPL# Interop & Concurrency Rules

## `.clz` Placement & Library Resolution
- `#USER_SIMPLSHARP_LIBRARY "Vendor.LibraryName"` takes the **assembly name without `.clz`** (or DLL extension).
- Place the matching `.clz` either **next to the `.usp`/`.smw` project files** (recommended for reproducible Git builds, matching `ReloadTheLibrariesWithOptions(0, 1, <projectDir>)`) or in `C:\Users\Public\Documents\Crestron\SIMPL\Usrsplus`. Keep `.clz` versions in sync across both locations — stale duplicates in `Usrsplus` shadow project-local builds during `SPlusCC` or SIMPL Windows refreshes.
- Use `#INCLUDEPATH` / `#USER_LIBRARY` only for `.usl` SIMPL+ function/constant libraries, never for `.clz` binaries.

## Public Boundary Rules
Keep the `.usp` ↔ `.clz` contract narrow, scalar, and deterministic:
- **Allowed public types:** `ushort` (`INTEGER`), `short` (`SIGNED_INTEGER`), `uint` (`LONG_INTEGER`), `int` (`SIGNED_LONG_INTEGER`), `string`, `SimplSharpString`, parameterless constructors (required for SIMPL+ object declarations), and delegates whose arguments are scalars or `SimplSharpString`. Always guard `SimplSharpString` against `null` before calling `.ToString()`.
- **Forbidden across the boundary:** generic types, nullable types (`int?`), collections (`List<T>`, `Dictionary<K,V>`), complex managed DTOs, async `Task`, or `out`/`ref` managed objects.
- **Array caveats:** avoid jagged/multi-dimensional or dynamically resized managed arrays across the boundary; prefer indexed scalar calls (`SetItem(ushort index, SimplSharpString value)`) or flat delimited strings when lengths vary.
- **`RegisterDelegate` vs `RegisterEvent`:** prefer explicit C# `delegate` properties (`public delegate void StatusCallback(ushort isReady, SimplSharpString message);`) with `RegisterDelegate(g_Module, OnStatus, HandleStatus)` and `Callback Function` for clean scalar/`SimplSharpString` marshaling. Use `RegisterEvent(g_Module, EventName, Handler)` only when consuming C# `event EventHandler<T>` members whose handler accepts `(ClassName sender, EventArgs args)` — verify both signatures match exactly or `SPlusCC` rejects the binding. Hook delegates/events in `.usp` `Function Main()` **after** `WaitForInitializationComplete()`:
  ```c
  Callback Function HandleStatus(INTEGER isReady, STRING message)
  {
      Is_Ready_Fb = isReady;
      Status_Fb$ = message;
  }

  Function Main()
  {
      WaitForInitializationComplete();
      RegisterDelegate(g_Module, OnStatus, HandleStatus);
      g_Module.Initialize(Device_ID);
  }
  ```
- Log a warning if a duplicate `RegisterDelegate` replaces an existing handler.
- Remember SIMPL+ passes 16-bit unsigned integers (`ushort`, `0..65535`); convert signed/percentage/tenths scaling explicitly at the boundary and document units in `#HELP_BEGIN`.

## Singleton / Registration Ordering (`BindAsInstance` Pattern)
SIMPL Windows does **not** guarantee `Bridge.Main()` runs before device module `Main()` functions:
- If device modules call `Orchestrator.Instance.Register(this)` before the Bridge runs `BindAsInstance()`, queue those devices in a `_pendingDevices` list on the temporary instance.
- Inside `ImportDevices(source)`, transfer **both** `_devices` and `_pendingDevices` (never hold nested locks across two instances).
- When `Bridge.Initialize()` finishes starting, flush `_pendingDevices` and fire per-device `OnInitialized(1)` callbacks.
- Enforce globally unique `Device_ID`s per Bridge (first-wins; reject duplicates with an explicit error log).
- Gate outbound state updates on registration acceptance so unregistered modules never emit traffic.

## Thread Safety, `CCriticalSection`, `CTimer` & Monotonic Time
- Use `Crestron.SimplSharp.CTimer` directly for sub-second timing (reusing the instance via `Reset(dueMs)` / `Stop()`); use coarser schedulers (`>= 250 ms`) only for polling/watchdogs/reconnects.
- **Never** acquire domain locks inside native `CTimer` callbacks or call `Stop()`/`Reset()`/`Dispose()` while holding domain locks. Dispatch native ticks with `CrestronInvoke.BeginInvoke` (`CrestronThreadPool` is internal on CF 3.5, and raw `System.Threading.ThreadPool` may be rejected by the 3-Series sandbox) using a generation/token check to reject stale ticks.
- Avoid blocking sleeps or unbounded retry loops in SIMPL+ events or callbacks; never hold locks across socket/HTTP I/O.
- Keep cryptographic checks (`HMACSHA256` with constant-time comparison, minimum key length checks) inside the managed SIMPL# layer, never as bypassable flags in `.usp`.
- On 3-Series, `CrestronEnvironment.TickCount` is a signed 32-bit int that wraps negative after ~24.85 days; wrap it with a monotonic 64-bit accumulator if computing uptimes or deadlines.

### Ready-to-Use `CCriticalSection` + `CTimer` (C# 3.0 / CF 3.5)
```csharp
using System;
using Crestron.SimplSharp;

public sealed class SafeDebouncer : IDisposable
{
    private readonly CCriticalSection _gate = new CCriticalSection();
    private CTimer _timer;
    private int _generation;
    private bool _disposed;
    private long _lastTickMs;
    private long _monotonicMs;

    public void Schedule(long delayMs)
    {
        CTimer timerToReset = null;
        int gen;
        _gate.Enter();
        try
        {
            if (_disposed) return;
            gen = ++_generation;
            if (_timer == null)
                _timer = new CTimer(OnTimerTick, gen, delayMs);
            else
                timerToReset = _timer;
        }
        finally { _gate.Leave(); }

        // Reset outside domain lock to avoid deadlocking native timer thread
        if (timerToReset != null) timerToReset.Reset(delayMs);
    }

    private void OnTimerTick(object state)
    {
        int tickGen = (int)state;
        CrestronInvoke.BeginInvoke(delegate(object unused)
        {
            _gate.Enter();
            try
            {
                if (_disposed || tickGen != _generation) return;
                // Do state work here; release _gate before any socket/HTTP call
            }
            finally { _gate.Leave(); }
        }, null);
    }

    public long MonotonicNowMs()
    {
        int raw = CrestronEnvironment.TickCount;
        _gate.Enter();
        try
        {
            uint cur = unchecked((uint)raw);
            uint prev = unchecked((uint)_lastTickMs);
            _monotonicMs += unchecked(cur - prev);
            _lastTickMs = cur;
            return _monotonicMs;
        }
        finally { _gate.Leave(); }
    }

    public void Dispose()
    {
        CTimer old;
        _gate.Enter();
        try
        {
            if (_disposed) return;
            _disposed = true;
            _generation++;
            old = _timer;
            _timer = null;
        }
        finally { _gate.Leave(); }
        if (old != null) { old.Stop(); old.Dispose(); }
        _gate.Dispose();
    }
}
```
> Use `TryEnter()` when dropping overlapping work is preferred over blocking; always pair `Enter()` with `Leave()` in `try/finally`.

## CF 3.5 Networking Patterns (Exact Namespaces!)
> **Namespace trap:** TCP/UDP sockets live in **`Crestron.SimplSharp.CrestronSockets`** (NOT `Crestron.SimplSharp.Net`). Only HTTP lives in **`Crestron.SimplSharp.Net.Http`**. All types below are verified from `SimplSharpHelperInterface.dll`.

### 1. `TCPClient` (`Crestron.SimplSharp.CrestronSockets`)
```csharp
using System;
using System.Text;
using Crestron.SimplSharp;
using Crestron.SimplSharp.CrestronSockets;

public sealed class LineTcpClient : IDisposable
{
    private readonly TCPClient _client;

    public LineTcpClient(string host, int port)
    {
        _client = new TCPClient(host, port, 4096);
        _client.SocketStatusChange += OnStatus;
    }

    public SocketErrorCodes Connect()
    {
        return _client.ConnectToServerAsync(OnConnected, null);
    }

    private void OnConnected(TCPClient client, object userObj)
    {
        if (client.ClientStatus == SocketStatus.SOCKET_STATUS_CONNECTED)
            client.ReceiveDataAsync(OnReceived);
    }

    private void OnReceived(TCPClient client, int bytesReceived)
    {
        if (bytesReceived <= 0) return; // peer closed or disconnected
        string chunk = Encoding.UTF8.GetString(client.IncomingDataBuffer, 0, bytesReceived);
        // Append chunk to framed buffer, then re-arm receive:
        if (client.ClientStatus == SocketStatus.SOCKET_STATUS_CONNECTED)
            client.ReceiveDataAsync(OnReceived);
    }

    private void OnStatus(TCPClient client, SocketStatus status) { /* handle reconnect outside lock */ }

    public SocketErrorCodes SendUtf8(string text)
    {
        byte[] data = Encoding.UTF8.GetBytes(text);
        return _client.SendData(data, data.Length);
    }

    public void Dispose()
    {
        _client.SocketStatusChange -= OnStatus;
        _client.DisconnectFromServer();
        _client.Dispose();
    }
}
```
- Key `SocketErrorCodes`: `SOCKET_OK (0)`, `SOCKET_CONNECTION_IN_PROGRESS (8)`, `SOCKET_NOT_CONNECTED (4)`, `SOCKET_SPECIFIED_PORT_ALREADY_IN_USE (11)`, `SOCKET_OPERATION_PENDING (15)`.
- Key `SocketStatus`: `NO_CONNECT (0)`, `WAITING (1)`, `CONNECTED (2)`, `CONNECT_FAILED (3)`, `BROKEN_REMOTELY (4)`, `BROKEN_LOCALLY (5)`, `LINK_LOST (9)`.
- **Half-close caveat:** CF 3.5 `TCPClient` does not expose `SocketShutdown.Send`; disconnect explicitly or use framed application EOF messages.

### 2. `TCPServer` (`Crestron.SimplSharp.CrestronSockets`)
```csharp
using System.Text;
using Crestron.SimplSharp;
using Crestron.SimplSharp.CrestronSockets;

public sealed class SimpleTcpServer
{
    private readonly TCPServer _server;

    public SimpleTcpServer(int port, int maxClients)
    {
        _server = new TCPServer("0.0.0.0", port, 4096, EthernetAdapterType.EthernetLANAdapter, maxClients);
    }

    public SocketErrorCodes Start()
    {
        return _server.WaitForConnectionsAlways(OnClientConnected);
    }

    private void OnClientConnected(TCPServer server, uint clientIndex)
    {
        server.ReceiveDataAsync(clientIndex, OnReceived, 0, null);
    }

    private void OnReceived(TCPServer server, uint clientIndex, int bytesReceived, object userObj)
    {
        if (bytesReceived <= 0) { server.Disconnect(clientIndex); return; }
        byte[] buf = server.GetIncomingDataBufferForSpecificClient(clientIndex);
        string text = Encoding.UTF8.GetString(buf, 0, bytesReceived);
        byte[] reply = Encoding.UTF8.GetBytes("ACK:" + text);
        server.SendDataAsync(clientIndex, reply, reply.Length, delegate(TCPServer s, uint idx, int n) { });
        if (server.ClientConnected(clientIndex))
            server.ReceiveDataAsync(clientIndex, OnReceived, 0, null);
    }

    public void Stop()
    {
        _server.DisconnectAll();
        _server.Stop(); // TCPServer has no Dispose() on CF 3.5
    }
}
```

### 3. `UDPServer` (`Crestron.SimplSharp.CrestronSockets`)
```csharp
using System.Text;
using Crestron.SimplSharp;
using Crestron.SimplSharp.CrestronSockets;

public sealed class SimpleUdpPeer : IDisposable
{
    private readonly UDPServer _udp;

    public SimpleUdpPeer(int port)
    {
        _udp = new UDPServer("0.0.0.0", port, 2048, EthernetAdapterType.EthernetLANAdapter);
    }

    public SocketErrorCodes Start()
    {
        SocketErrorCodes err = _udp.EnableUDPServer(IPAddress.Any, _udp.PortNumber);
        if (err == SocketErrorCodes.SOCKET_OK)
            err = _udp.ReceiveDataAsync(OnReceived);
        return err;
    }

    private void OnReceived(UDPServer server, int bytesReceived)
    {
        if (bytesReceived > 0)
        {
            string fromIp = server.IPAddressLastMessageReceivedFrom;
            int fromPort = server.IPPortLastMessageReceivedFrom;
            string payload = Encoding.UTF8.GetString(server.IncomingDataBuffer, 0, bytesReceived);
            // Process payload, reply via SendData(bytes, bytes.Length, fromIp, fromPort)
        }
        server.ReceiveDataAsync(OnReceived);
    }

    public void Dispose()
    {
        _udp.DisableUDPServer();
        _udp.Dispose();
    }
}
```

### 4. `HttpClient` (`Crestron.SimplSharp.Net.Http`)
```csharp
using Crestron.SimplSharp.Net.Http;

public static string PostJson(string url, string jsonBody)
{
    HttpClient client = new HttpClient();
    client.KeepAlive = false;
    client.TimeoutEnabled = true;
    client.Timeout = 10; // seconds

    HttpClientRequest req = new HttpClientRequest();
    req.Url.Parse(url);
    req.RequestType = RequestType.Post;
    req.Header.ContentType = "application/json";
    req.ContentString = jsonBody;

    using (HttpClientResponse resp = client.Dispatch(req))
    {
        if (resp.Code < 200 || resp.Code >= 300)
            throw new System.InvalidOperationException("HTTP " + resp.Code);
        return resp.ContentString;
    }
}
```
- `HttpClientResponse` implements `Dispose()` — always wrap `Dispatch(req)` in `using` to avoid exhausting socket pools.
- Use `DispatchAsyncEx(req, callback, userObj)` to keep SIMPL+ / UI threads non-blocking.
- **3-Series TLS note:** CF 3.5 `HttpClient`/`SecureTCPClient` relies on legacy firmware TLS stacks; if an endpoint requires modern TLS 1.2+ ciphers / WebSockets, use the dual-engine carrier pattern (`ManagedTransport` `net472` on 4-Series) documented in [simpl-sharp-solution-and-csproj.md](simpl-sharp-solution-and-csproj.md).

## JSON on CF 3.5 (`SimplSharpNewtonsoft.dll`)
Crestron bundles **`SimplSharpNewtonsoft.dll`** (in `Cresdb\Programming\Libraries\`) exposing **`Newtonsoft.Json`** and **`Newtonsoft.Json.Linq`** (do **not** install NuGet `Newtonsoft.Json.Compact` — reference `SimplSharpNewtonsoft.dll` with `<Private>True</Private>` and bundle it in the `.clz`!).

```csharp
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

// Serialize (C# 3.0 compatible — no object-initializer reliance required)
JsonSerializerSettings settings = new JsonSerializerSettings();
settings.NullValueHandling = NullValueHandling.Ignore;
string json = JsonConvert.SerializeObject(dto, Formatting.None, settings);

// Safe dynamic parsing without System.Text.Json or dynamic keyword
JObject obj = JObject.Parse(json);
JToken tok;
string name = obj.TryGetValue("name", out tok) && tok.Type != JTokenType.Null ? (string)tok : string.Empty;
int level = obj.TryGetValue("level", out tok) && tok.Type == JTokenType.Integer ? (int)tok : 0;
JArray items = obj["items"] as JArray;
if (items != null)
{
    for (int i = 0; i < items.Count; i++)
    {
        JObject entry = items[i] as JObject;
        // read entry fields safely
    }
}
```
- Avoid `dynamic` (not in C# 3.0 / CF 3.5). Prefer `JObject`/`TryGetValue` or strongly typed DTOs with parameterless constructors and public getters/setters.

## Frequent `csc.exe` 3.5 / CF 3.5 / `Signer.exe` Errors & Fixes
| Error | Root Cause | Exact Fix |
|---|---|---|
| `error CS1674` on `HMACSHA256` | `Crestron.SimplSharp.Cryptography.HMACSHA256` does **not** implement `IDisposable` | Remove `using (...)` and make desktop test stubs non-`IDisposable`. |
| `error CS0246`: `AssemblyFileVersion` not found | CF 3.5 lacks `AssemblyFileVersionAttribute` | Remove `[assembly: AssemblyFileVersion(...)]`; keep `[assembly: AssemblyVersion("...")]`. |
| `error CS0246` / `CS0234` on `TCPClient` / `Net.Sockets` | Wrong namespace or missing reference | Use `Crestron.SimplSharp.CrestronSockets` (`SimplSharpHelperInterface.dll`) and `SimplSharpNewtonsoft.dll` for JSON. |
| `error CS0518` / `CS0433` (`Object` / `mscorlib` conflict) | Desktop `mscorlib` leaked into CF 3.5 compile | Set `<NoStdLib>true</NoStdLib>`, `<TargetCompactFramework>true</TargetCompactFramework>`, and `FrameworkPathOverride` / `CompactFrameworkPath` to `WindowsCE`. |
| `error CS1056` / `CS1002` / syntax errors on `$""`, `?.`, `=>`, `async` | Modern C# syntax passed to legacy `v3.5\csc.exe` | Write strict **C# 3.0** (`string.Format`, explicit `null` checks, `delegate`, `CrestronInvoke.BeginInvoke`). |
| `error CS0012` (type defined in unreferenced assembly) | Missing Crestron SDK assembly reference | Add `SimplSharpHelperInterface.dll`, `SimplSharpCustomAttributesInterface.dll`, `SimplSharpCryptographyInterface.dll`, or `SimplSharpNewtonsoft.dll`. |
| `error CS1502` / `CS1503` on `SimplSharpString` / `CTimer` | Passing `string` where `SimplSharpString` or mismatched delegate arity is expected | Construct `new SimplSharpString(s)` and match exact `CTimerCallbackFunction(object)` / `TCPClient*` delegate signatures. |
| `VerifyAssembly returned false` or 3-Series rejects DLL | Compiled with VS2022 Roslyn, signed with `CSharpCompiler.SignAssembly`, or missing `AssemblyInfoAttribute` | Build CF 3.5 with `Framework\v3.5\csc.exe`, patch via x86 `Signer.cs` (`Mono.Cecil`), and sign with `SIMPLSharpService.VerifyAssembly` (thumbprint `258CCE9B7DA79C8D5C33431BDA2DD32CB64AEC7D`). |

## Desktop Unit Tests Without Masking CF 3.5 Bugs
When building `.NET` host test harnesses with SDK stubs:
- Match exact Crestron signatures and **interfaces** — specifically, stub `Crestron.SimplSharp.Cryptography.HMACSHA256` as a sealed class with **no `IDisposable`** (do **not** inherit from `System.Security.Cryptography.HMACSHA256`, or desktop tests will pass while CF 3.5 fails with `CS1674`).
- Test replay/sequence validation, `BindAsInstance()` preserving `_pendingDevices`, duplicate `Device_ID` rejection, buffer fragmentation, and stale-timer generation rejection.
- Keep a clean CF 3.5 compile (`scripts/build_simplsharp_clz.py`) + dual-target `.usp` compile (`scripts/build_simplplus.py`) in CI/review; never treat a desktop harness pass as CF 3.5 or hardware acceptance.

## Toolchain Reproducibility
- Pin MSBuild, CF 3.5 `csc.exe`, x86 `csc.exe`, `SPlusCC.exe`, Crestron SDK DLLs, and `Signer.cs` hashes in a lockfile for production builds.
- Never silently regenerate a toolchain lockfile on Python/OS upgrades; update intentionally and record the new artifact SHA-256.
