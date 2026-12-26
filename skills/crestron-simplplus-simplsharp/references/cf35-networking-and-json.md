# CF 3.5 Networking & JSON (`SimplSharpHelperInterface`, `SimplSharpNewtonsoft`)

Companion to [simpl-plus-sharp-interop.md](simpl-plus-sharp-interop.md).

> **Namespace trap:** TCP/UDP sockets live in **`Crestron.SimplSharp.CrestronSockets`** (NOT `Crestron.SimplSharp.Net`). Only HTTP lives in **`Crestron.SimplSharp.Net.Http`**.

## 1. `TCPClient` (`Crestron.SimplSharp.CrestronSockets`)
```csharp
using System;
using System.Text;
using Crestron.SimplSharp;
using Crestron.SimplSharp.CrestronSockets;

public sealed class LineTcpClient : IDisposable
{
    private readonly TCPClient _client;
    public LineTcpClient(string host, int port) { _client = new TCPClient(host, port, 4096); _client.SocketStatusChange += OnStatus; }
    public SocketErrorCodes Connect() { return _client.ConnectToServerAsync(OnConnected, null); }
    private void OnConnected(TCPClient client, object userObj)
    {
        if (client.ClientStatus == SocketStatus.SOCKET_STATUS_CONNECTED) client.ReceiveDataAsync(OnReceived);
    }
    private void OnReceived(TCPClient client, int bytesReceived)
    {
        if (bytesReceived <= 0) return; // peer closed or disconnected
        string chunk = Encoding.UTF8.GetString(client.IncomingDataBuffer, 0, bytesReceived);
        // Append chunk to framed buffer, then re-arm receive:
        if (client.ClientStatus == SocketStatus.SOCKET_STATUS_CONNECTED) client.ReceiveDataAsync(OnReceived);
    }
    private void OnStatus(TCPClient client, SocketStatus status) { /* handle reconnect outside lock */ }
    public SocketErrorCodes SendUtf8(string text) { byte[] data = Encoding.UTF8.GetBytes(text); return _client.SendData(data, data.Length); }
    public void Dispose() { _client.SocketStatusChange -= OnStatus; _client.DisconnectFromServer(); _client.Dispose(); }
}
```
- Key `SocketErrorCodes`: `SOCKET_OK (0)`, `SOCKET_NOT_CONNECTED (4)`, `SOCKET_CONNECTION_IN_PROGRESS (8)`, `SOCKET_SPECIFIED_PORT_ALREADY_IN_USE (11)`, `SOCKET_OPERATION_PENDING (15)`.
- Key `SocketStatus`: `NO_CONNECT (0)`, `WAITING (1)`, `CONNECTED (2)`, `CONNECT_FAILED (3)`, `BROKEN_REMOTELY (4)`, `BROKEN_LOCALLY (5)`, `LINK_LOST (9)`.
- **Half-close caveat:** CF 3.5 `TCPClient` lacks `SocketShutdown.Send`; disconnect explicitly or use framed application EOF messages.

## 2. `TCPServer` (`Crestron.SimplSharp.CrestronSockets`)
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

    public SocketErrorCodes Start() { return _server.WaitForConnectionsAlways(OnClientConnected); }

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

    public void Stop() { _server.DisconnectAll(); _server.Stop(); } // no Dispose() on CF 3.5
}
```

## 3. `UDPServer` (`Crestron.SimplSharp.CrestronSockets`)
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
        if (err == SocketErrorCodes.SOCKET_OK) err = _udp.ReceiveDataAsync(OnReceived);
        return err;
    }

    private void OnReceived(UDPServer server, int bytesReceived)
    {
        if (bytesReceived > 0)
        {
            string fromIp = server.IPAddressLastMessageReceivedFrom;
            int fromPort = server.IPPortLastMessageReceivedFrom;
            string payload = Encoding.UTF8.GetString(server.IncomingDataBuffer, 0, bytesReceived);
            // reply via SendData(bytes, bytes.Length, fromIp, fromPort)
        }
        server.ReceiveDataAsync(OnReceived);
    }

    public void Dispose() { _udp.DisableUDPServer(); _udp.Dispose(); }
}
```

## 4. `HttpClient` (`Crestron.SimplSharp.Net.Http`)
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
- Always wrap `Dispatch(req)` in `using` to avoid exhausting socket pools; use `DispatchAsyncEx` for non-blocking calls.
- **3-Series TLS note:** CF 3.5 TLS uses legacy firmware stacks. For modern TLS 1.2+ / WebSockets, use the dual-engine `net472` pattern in [simpl-sharp-solution-and-csproj.md](simpl-sharp-solution-and-csproj.md).

## 5. JSON on CF 3.5 (`SimplSharpNewtonsoft.dll`)
Reference **`SimplSharpNewtonsoft.dll`** (`Cresdb\Programming\Libraries\`) with `<Private>True</Private>` and bundle it in the `.clz` (use `--add-newtonsoft` with `scripts/build_simplsharp_clz.py`). Do **not** install NuGet `Newtonsoft.Json.Compact`.

```csharp
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

JsonSerializerSettings settings = new JsonSerializerSettings();
settings.NullValueHandling = NullValueHandling.Ignore;
string json = JsonConvert.SerializeObject(dto, Formatting.None, settings);

JObject obj = JObject.Parse(json);
JToken tok;
string name = obj.TryGetValue("name", out tok) && tok.Type != JTokenType.Null ? (string)tok : string.Empty;
int level = obj.TryGetValue("level", out tok) && tok.Type == JTokenType.Integer ? (int)tok : 0;
```
- Avoid `dynamic` (unavailable in C# 3.0 / CF 3.5). Prefer `JObject`/`TryGetValue` or strongly typed DTOs with parameterless constructors.
