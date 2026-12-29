# Crestron 3-Series Console Command Reference

> **Provenance:** Live-harvested `HELP ALL` from physical **CP3N** (`v1.8001.6346.26002`, PUF `1.8001.0299`, **219 commands**: 213 OS + 6 program `(*)`), cross-referenced with **Crestron Toolbox** (`CMVPTLib32.dll` + `Devices.rzinis` 3,831 `.rini` definitions) and community/OLH `HIDHELP` references.
> **Companion docs:** For 4-Series Linux commands & 3-Series vs 4-Series diff, see [console-commands-4series.md](console-commands-4series.md). For Crestron Home (`CH` / `PYNG` / C-Wolf), see `crestron-home-engineering` → `references/console-commands-crestron-home.md`. For MCP `ib_diagnostics` (`56` allowlisted safe entries) vs `ib_console_write`, see [simplaccess-runtime-ops.md](simplaccess-runtime-ops.md).

## Quick Safety & Discovery Rules

- **Query syntax safely:** Append ` ?` to any command (e.g., `PROGLOAD ?`, `IPT ?`, `DBGSIGNAL ?`) to inspect exact firmware flags without mutating state.
- **Categories omitted from `HELP ALL`:** On 3-Series, `HELP` lists category scopes (`HELP DEVICE`, `HELP ETHERNET`, `HELP FILE`, `HELP SYSTEM`, `HELP RF`, `HELP OSD`, `HELP RAVA`, `HELP BACNET`, `HELP USER`, `HELP CRESTIMERENG`, `HELP xxx*`). Always check `HELP BACNET` / `HELP CRESTIMERENG` / `HIDHELP ALL` when hunting undocumented commands.
- **Program instance redirection `(*)`:** Commands marked `(*)` accept `:<slot>` (1–10) after the verb (e.g., `SPLUSTASKS:2`, `PROGUPTIME:3`, `UCMD:1 "status"`).
- **Safety tiers:** **`RO`** = read-only query; **`Safe-Write`** = reversible config/logging/diagnostic toggle (turn verbose traces OFF after capture); **`Destructive`** = reboots, wipes, program stop/load/reset, auth/TLS/user changes, or flash/NVRAM erasure.
- **MCP guardrails:** `ib_diagnostics(action="console")` runs the `56` read-only safe entries (including `PROGCOMMENTS:<1-10>`, `APPSTAT -P:<1-10>`, `IPT -P:<1-10|ALL> [-T]`, `IPTABLE -P:<1-10|ALL> [-T]`); bare `PROGLOAD` is excluded. `ib_console_write` enables `PROGRESET`, `PROGLOAD`, `REBOOT`, `ERRLOG CLEAR`, `COMPACT`, `NVRAMTEST`, `HOSTNAME`, `TIMEZONE` only when the project is unlocked via the Standalone AI Access Popup. Factory wipes (`RESTORE`, `INITIALIZE`, `FORMAT`, `BETACLEANUP`, `DEL`, password/SSL commands) are permanently hard-denied.

---

## 1. Complete Live 3-Series `HELP ALL` Catalog (219 Commands — CP3N `v1.8001.6346.26002`)

### System Info, Time, Licensing, Cloud & Recovery (29)

| Command | Access | Safety | Description |
|---|---|---|---|
| `ADDLICense` | Administrator | **Safe-Write** | Add application license. |
| `APPLEHOMEKIT` | Programmer | **Safe-Write** | Enables/Disables Apple Home Kit on control system |
| `BYE` | Operator | **RO** | Close user session for this connection |
| `CARDS` | Operator | **RO** | Display Cards Detected in System |
| `DELLICense` | Administrator | **Destructive** | Delete application(s) license. |
| `ECHO` | Operator | **Safe-Write** | Enable/disable character echoing |
| `ENABLEFEature` | Administrator | **Safe-Write** | Enable/disable optional features |
| `FORCEDREBOOT` | Operator | **Destructive** | Forces system reboot |
| `GETCODE` | Operator | **RO** | Retrieve code needed for eControl2 activation |
| `HELP` | Operator | **RO** | Display help screens |
| `HKPAUSE` | Programmer | **Safe-Write** | Pause bridge |
| `HKRESTORE` | Programmer | **Destructive** | Restore bridge to default and remove all registered devices |
| `HKRESUME` | Programmer | **Safe-Write** | Resume bridge |
| `INFO` | Operator | **RO** | Print Software Capabilities |
| `LOGOFF` | User or Connect | **RO** | Logoff current user |
| `MYCRESTRON` | Programmer | **Safe-Write** | Setup MyCrestron Domain & Password, and attempt to register system |
| `REBOOT` | Operator | **Destructive** | Perform system reboot |
| `RESTORe` | Administrator | **Destructive** | Restore factory defaults |
| `SHOWHW` | Operator | **RO** | Display hardware configuration |
| `SHOWLICENSE` | Operator | **RO** | Display list of licensed application(s). |
| `SHOWLICENSEEX` | Operator | **RO** | Display list of licensed application(s). |
| `SNTP` | Administrator | **Safe-Write** | Configure network time synchronization |
| `SYSTEMKEY` | Administrator | **RO** | Display system key. |
| `TIMEdate` | Administrator | **Safe-Write** | Set the time and date |
| `TIMEZone` | Administrator | **Safe-Write** | Set the timezone |
| `TRANSFERLICense` | Administrator | **Destructive** | Transfer application license. |
| `UPTIME` | Operator | **RO** | Display the time the system is running |
| `VERsion` | Operator | **RO** | Version Command |
| `WHOAmi` | Operator | **RO** | Display current user's identity |

### Program, SIMPL, SIMPL+ & SIMPL# Pro (13)

| Command | Access | Safety | Description |
|---|---|---|---|
| `CSPROJECTload` | Administrator | **Safe-Write** | Load the project in Control System |
| `CSPROJECTRemove` | Administrator | **Destructive** | Remove the project from Control System |
| `LISTACTIVEMODULES` | Operator | **RO** | (*) Get a list of active S+ Modules. |
| `PROGREGister` | Programmer | **Safe-Write** | Registers/Unregisters the specified program |
| `PROGRESet` | Operator | **Destructive** | Restarts the specified program |
| `PROGUPTIME` | Operator | **RO** | (*) Display the time the program is running |
| `SPLUSTasks` | Operator | **RO** | (*) Get a list of running S+ Tasks. |
| `SSDEBUGENABLE` | Administrator | **Safe-Write** | Enable/disable S+ and S# application debugging for programmers |
| `SSPTASKs` | Operator | **RO** | (*) Show currently executing user threads in SIMPL# Pro. |
| `STARTPROGAFTERROUTER` | Programmer | **Safe-Write** | Delay starting programs until Control Subnet router has been initialized |
| `STOPPROGram` | Operator | **Destructive** | Stops the specified program |
| `UCMD` | Operator | **Safe-Write** | (*) Send a command from the console to the user program |
| `USERPROGCMD` | Operator | **Safe-Write** | (*) Send a command from the console to the user program |

### Network, Routing, Control Subnet & Web Server (39)

| Command | Access | Safety | Description |
|---|---|---|---|
| `ADDDns` | Administrator | **Safe-Write** | Add an entry to DNS server List |
| `ADDPOrtmap` | Administrator | **Safe-Write** | Add a port map to the port forwarding table. |
| `AUTONEGot` | Administrator | **Safe-Write** | Set auto negotiation for Ethernet Device |
| `CLOUDPROXYAUTH` | Administrator | **Safe-Write** | Sets the authentication method for connecting to a proxy |
| `CLOUDPROXYURL` | Administrator | **Safe-Write** | Sets the url of the proxy used to make requests |
| `CORE3XPANELWEB` | Programmer | **Safe-Write** | Configure the core3 XPanel Flash policy server |
| `CSINAutomode` | Operator | **RO** | Display if the router is in the automatic/Manual mode |
| `CSROUTerprefix` | Administrator | **Safe-Write** | Display or Configure Control Subnet's Static Router Prefix. |
| `DEFRouter` | Administrator | **Safe-Write** | Set default router. |
| `DHCP` | Administrator | **Safe-Write** | Enable/disable dynamic IP addressing. |
| `DHCPLeases` | Administrator | **RO** | Display Control Subnet's DHCP Leases. |
| `DHCPOPT` | Administrator | **Safe-Write** | Sets DHCP Server Options |
| `DOMAinname` | Administrator | **Safe-Write** | Set the domain name for DNS environment |
| `DOMAINNAMEEx` | Administrator | **Safe-Write** | Set the domain name for multiple adapters |
| `ETHWdog` | Administrator | **Safe-Write** | Enable/disable Ethernet Watchdog. |
| `HOSTname` | Administrator | **Safe-Write** | Set the host name for DNS environment |
| `ICMP` | Administrator | **Safe-Write** | Enable/disable ICMP ping |
| `ICMPREDIRECT` | Administrator | **Safe-Write** | Enable/disable ICMP Redirect |
| `IPAddress` | Administrator | **Safe-Write** | Set IP address. |
| `IPCONFIG` | Operator | **RO** | Display/Configure IP Settings |
| `IPMask` | Administrator | **Safe-Write** | Set IP Subnet Mask. |
| `ISOLATENETworks` | Administrator | **Destructive** | Isolate The LAN and Control Subnet Networks. |
| `KILLSOCKET` | Administrator | **Destructive** | Close an active TCP console socket |
| `LISTDNS` | Operator | **RO** | Display the list of DNS servers |
| `NATENAble` | Operator | **Safe-Write** | Enable/disable Network Address Translator (NAT) |
| `NETSTAT` | Operator | **RO** | Displays protocol statistics and current TCP/IP network connections |
| `PING` | Operator | **RO** | Ping Remote Node |
| `REMDns` | Administrator | **Safe-Write** | Remove an entry to DNS server List |
| `REMPOrtmap` | Administrator | **Safe-Write** | Remove a port map from the port forwarding table. |
| `RESERVEDLeases` | Administrator | **Safe-Write** | Display/Update Control Subnet's Reserved DHCP Leases. |
| `ROUTERUPLOAD` | Administrator | **Destructive** | Upload firmware to the router |
| `ROUTERUPTIME` | Operator | **RO** | Indicates router uptime |
| `SHOWARPtable` | Operator | **RO** | Display interface ARP table |
| `SHOWPORTMAP` | Administrator | **RO** | Display the current portmaps for the router. |
| `TESTDNS` | Operator | **RO** | Test DNS Server |
| `WEBINIT` | Programmer | **Safe-Write** | Initialize Webserver default file. |
| `WEBPORT` | Administrator | **Safe-Write** | Set port number for Webserver. |
| `WEBSERVer` | Administrator | **Safe-Write** | Enable/disable Webserver. |
| `WHO` | Administrator | **RO** | Generate a report of the Ethernet consoles |

### Security, Auth, Users, TLS/SSL, SSH & 802.1X (68)

| Command | Access | Safety | Description |
|---|---|---|---|
| `8021XAUthenticate` | Administrator | **Safe-Write** | Enable/Disable 802.1x Authentication. |
| `8021XDOMain` | Administrator | **Safe-Write** | Configure/View 802.1x Domain Name. |
| `8021XMEThod` | Administrator | **Safe-Write** | Configure/View EAP Method. |
| `8021XPASsword` | Administrator | **Safe-Write** | Configure 802.1x Password. |
| `8021XSENdpeapver` | Administrator | **Safe-Write** | Enable/Disable 802.1x Peap version reporting. |
| `8021XTRUStedcas` | Administrator | **RO** | Select/List 802.1x Trusted CA Certificates. |
| `8021XUSERname` | Administrator | **Safe-Write** | Configure/View 802.1x User Name. |
| `8021XVALidateserver` | Administrator | **Safe-Write** | Require Validation Of 802.1x Authentication Server's Certificate. |
| `ADDBLOCKEDip` | Administrator | **Destructive** | Add an IP Address to the blocked list |
| `ADDDOMAINGroup` | Administrator | **Safe-Write** | Add a domain group to this control system |
| `ADDGroup` | Administrator | **Safe-Write** | Create a new local group |
| `ADDLOCKEDUser` | Administrator | **Destructive** | Add a user account to the locked list |
| `ADDUSER` | Administrator | **Destructive** | Create a new local user |
| `ADDUSERTogroup` | Administrator | **Destructive** | Add an existing local or domain user to an existing local group |
| `ADLOGIn` | Administrator | **Safe-Write** | Login to Active Directory server |
| `ADLOGOut` | Administrator | **Safe-Write** | Logout from Active Directory server |
| `AUDITLogging` | Administrator | **Safe-Write** | Display or Change the current audit logging operation. |
| `AUTHentication` | Administrator | **Destructive** | Authentication on/off |
| `CERTIFicate` | Administrator | **Safe-Write** | Add, Remove, List or View Certificates |
| `CIPHER` | Administrator | **Safe-Write** | Set/Get the class of ciphers/algorithms used for the encryption |
| `CLEARAUDITLOG` | Administrator | **Destructive** | Clear the audit log. |
| `CLEARCSAUTHENTICATION` | Administrator | **Destructive** | Clear Control System Authentication credentials. |
| `DELETEDOMAINGroup` | Administrator | **Destructive** | Delete a domain group that was previously added to this control system |
| `DELETEGroup` | Administrator | **Destructive** | Delete an existing local group |
| `DELETEUser` | Administrator | **Destructive** | Delete an existing local user |
| `GETAUDITLOG` | Administrator | **RO** | Retrieve the audit log. |
| `GETPAsswordrule` | Administrator | **RO** | Get password rules for local users |
| `JWTALLOWSELFSIGNEdconne` | Administrator | **Safe-Write** | Whether to use Fusion end point with self-signed certificate |
| `JWTPUBLICKEYSOUrce` | Administrator | **Safe-Write** | Add Public certificate server url |
| `JWTPUBLICKEYSTAtus` | Administrator | **RO** | Details of the public key source |
| `LISTBLOCKEDip` | Administrator | **RO** | List the blocked IP addresses |
| `LISTDOMAINGroups` | Administrator | **RO** | List domain groups that were added to this control system |
| `LISTGROUPS` | Administrator | **RO** | List existing local groups |
| `LISTGROUPUsers` | Administrator | **RO** | List all existing (local and domain) users in an existing local group |
| `LISTLOCKEDUsers` | Administrator | **RO** | List the locked user accounts |
| `LISTUSERS` | Administrator | **RO** | List of users authenticated on this system |
| `NTLMAUthentication` | Administrator | **Safe-Write** | Enable web server NTLM authentication. |
| `OCSP` | Administrator | **Safe-Write** | Display/Set OCSP configuration for SSL communication. |
| `PRINTAUDITLOG` | Administrator | **RO** | Print the audit log. |
| `REMBLOCKEDip` | Administrator | **Destructive** | Remove an IP Address from the blocked list |
| `REMLOCKEDUser` | Administrator | **Destructive** | Remove a user account from the locked list |
| `REMOVEUserfromgroup` | Administrator | **Destructive** | Remove an existing local or domain user from an existing local group |
| `RESETPassword` | Administrator | **Destructive** | Reset an existing local user's password |
| `SECURECIPport` | Programmer | **Safe-Write** | Set Secure(SSL) port number for CIP |
| `SECUREGatewaymode` | Administrator | **Safe-Write** | Set/Display secure gateway operation mode. |
| `SECUREWebport` | Administrator | **Safe-Write** | Set Secure(SSL) port number for Web. |
| `SECUREWEBSocketport` | Programmer | **Safe-Write** | Set secure Websocket port |
| `SETCIPCIPHERS` | Administrator | **Safe-Write** | Enable/Disable ciphers used by CIP for SSL connections. |
| `SETCSAUTHENTICATION` | Administrator | **Safe-Write** | Set Control System Authentication credentials. |
| `SETLOCKOUTTIME` | Administrator | **Safe-Write** | Set time that an IP is blocked from login |
| `SETLOGINAttempts` | Administrator | **Safe-Write** | Set the number of login attempts before blocking IP |
| `SETLogoffidletime` | Administrator | **Safe-Write** | Set idle time allowed before current user is automatically logged off |
| `SETPAsswordrule` | Administrator | **Safe-Write** | Set password rules for local users |
| `SETUSERLOCKOUTTIME` | Administrator | **Safe-Write** | Set time that a user is blocked from login |
| `SETUSERLOGINAttempts` | Administrator | **Safe-Write** | Set the number of login attempts before blocking the User |
| `SSHPORT` | Administrator | **Safe-Write** | Set/Get the SSH Port |
| `SSHSERVer` | Administrator | **Safe-Write** | Configure the SSH server and the public keys |
| `SSL` | Administrator | **Destructive** | Display/Set SSL type. |
| `SSLVERIFY` | Administrator | **Safe-Write** | Display/Set SSL certificate verification. |
| `SUPPORTCIPSHA1Ciph` | Administrator | **Safe-Write** | Enable/Disable use of RSA-SHA1 ciphers. |
| `SUPPORTRSAAES128ciph` | Administrator | **Safe-Write** | Enable/Disable use of TLS_RSA_WITH_AES_128_CBC_SHA cipher. |
| `TELNETport` | Administrator | **Safe-Write** | Enable/disable the Telnet port |
| `TLSVERsion` | Administrator | **Safe-Write** | Set the minimum TLS version. |
| `UPDATEPassword` | Operator | **Safe-Write** | Update current local user's password |
| `USERINFOrmation` | Administrator | **RO** | Show access information for a specific user. |
| `USERPAGEAuth` | Administrator | **Safe-Write** | User Web Page Authentication on/off |
| `WEBLOGINDEFaultdomain` | Administrator | **Safe-Write** | Set Web Default AD Domain name. |
| `WEBSOCKETTOKEN` | Administrator | **Safe-Write** | Manage JWT authorization token |

### IP Table, CIP, Cresnet & Passthrough (16)

| Command | Access | Safety | Description |
|---|---|---|---|
| `ADDMaster` | Programmer | **Safe-Write** | Add a master entry to IP table |
| `ADDPeer` | Programmer | **Safe-Write** | Add a peer(slave) entry to IP table |
| `BRIDGEDEBUG` | Programmer | **Safe-Write** | Turn on/off bridge debug |
| `CIPPORT` | Programmer | **Safe-Write** | Set port number for CIP |
| `HEARTBEATtimeout` | Administrator | **Safe-Write** | Set TCP Socket Send Timeout value in Milliseconds |
| `IPTable` | Operator | **RO** | Display IP Table |
| `LOADIPTABle` | Programmer | **Safe-Write** | Load New IPTable |
| `MIPTable` | Programmer | **RO** | Display Master IP Table |
| `NUMNOHBRESPonsecnt` | Administrator | **Safe-Write** | Set maximum number of no response allowed for CIP Heartbeat Messaging |
| `PASSTO` | Operator | **Safe-Write** | Enter passto mode console<->device |
| `REMMaster` | Programmer | **Safe-Write** | Remove a master entry to IP table |
| `REMPeer` | Programmer | **Safe-Write** | Remove a peer(slave) entry to IP table |
| `REPORTCRESNET` | Operator | **RO** | Show all devices on the main cresnet leg |
| `SOCKETSendtimeout` | Administrator | **Safe-Write** | Set TCP Socket Send Timeout value in Milliseconds |
| `TCPKEEPALIVE` | Programmer | **Safe-Write** | Enable/disable TCP Keep Alive |
| `UPLOAD` | Programmer | **Destructive** | )Load file into cresnet device |

### Diagnostics, Logs, Memory & Toolbox Client (21)

| Command | Access | Safety | Description |
|---|---|---|---|
| `BROADcast` | Operator | **Safe-Write** | Enable/disable broadcasting of errors. |
| `CLEARerr` | Operator | **Safe-Write** | Clears the current error log. |
| `DATASTOREDELete` | Programmer | **Destructive** | Clear the Logs for the Specified Program |
| `DATASTOREEXPORT` | Administrator | **Safe-Write** | Export to XML file |
| `DATASTOREIMPORt` | Operator | **Safe-Write** | Import from XML file |
| `DATASTORESTATus` | Operator | **RO** | The Data Store Status |
| `ERRlog` | Operator | **RO** | Prints the current error log. |
| `FREE` | Operator | **RO** | Show available file space |
| `NVRAMREBOOT` | Operator | **RO** | Print reboot information |
| `PERSISTENTLOG` | Administrator | **Safe-Write** | Start PersistentLog on system boot |
| `RAMFree` | Operator | **RO** | Show available RAM file space |
| `REMOTESYSlog` | Administrator | **Safe-Write** | Enable/disable remote system logging of errors. |
| `REMOVETBCLIENT` | Programmer | **Safe-Write** | Removes Console Client Configuration |
| `RMLOGerr` | Operator | **Safe-Write** | Enable logging errors to the file. |
| `SETTBCLIENTCONNFRVR` | Programmer | **Safe-Write** | Set Console Client to try and reconnect after a disconnect |
| `SETTBCLIENTIPA` | Programmer | **Safe-Write** | Set Console Client Server IP Address |
| `SETTBCLIENTNUMRETRY` | Programmer | **Safe-Write** | Set Console Client number of retries |
| `SETTBCLIENTPORTNUM` | Programmer | **Safe-Write** | Set Console Client Server Port Number |
| `SHOWEXTRAerrors` | Operator | **Safe-Write** | Enables extended errors |
| `STARTTBCLIENT` | Programmer | **Safe-Write** | Enables Console Client Connection |
| `STOPTBCLIENT` | Programmer | **Safe-Write** | Disable Console Client Connection |

### Filesystem, Storage, NVRAM & Auto-Update (33)

| Command | Access | Safety | Description |
|---|---|---|---|
| `AUCANCEL` | Administrator | **Safe-Write** | Cancel the auto update in progress. |
| `AUCHECKNOW` | Administrator | **Safe-Write** | Check for updates now. |
| `AUDEVCONNECTPASS` | Administrator | **Safe-Write** | Get/Set the password used by auto update to login to Crestron devices. |
| `AUDEVCONNECTUSER` | Administrator | **Safe-Write** | Get/Set the username used by auto update to login to Crestron devices. |
| `AUENABLE` | Administrator | **Safe-Write** | Enable/disable automatic updates. |
| `AUFORCEUPDATENOW` | Administrator | **Destructive** | Force updates now. |
| `AUMANIFESTURL` | Administrator | **Safe-Write** | Get or Set auto updater manifest URL. |
| `AUPASSWORD` | Administrator | **Safe-Write** | Get/Set the password used by auto update to login to the update server. |
| `AUPLUGINCATALOGURL` | Administrator | **Safe-Write** | Get or Set auto updater plugin catalog URL. |
| `AUPOLLINTERVAL` | Administrator | **Safe-Write** | Set how long to wait before checking for updates again. |
| `AUSTATUS` | Programmer | **RO** | Reports the auto update status. |
| `AUTIME` | Administrator | **Safe-Write** | Set a scheduled time for when to check for updates. |
| `AUUSERNAME` | Administrator | **Safe-Write** | Get/Set the username used by auto update to login to the update server. |
| `CD` | Operator | **RO** | Change Directory |
| `COPYfile` | Programmer | **Safe-Write** | Copy a file to a different directory |
| `DELete` | Programmer | **Destructive** | Remove file(s) |
| `DIR` | Operator | **RO** | List files and directories in current directory |
| `ERASE` | Programmer | **Destructive** | Remove file(s) |
| `FGETfile` | Programmer | **Safe-Write** | Uses built-in (S)FTP/HTTP(S) client to transfer file from the server to ROM |
| `FORMAT` | Programmer | **Destructive** | Format external memory card |
| `FPUTfile` | Operator | **Safe-Write** | Uses built-in (S)FTP/HTTP(S) client to transfer file from ROM to the server |
| `INITIALIZE` | Programmer | **Destructive** | Clear file system |
| `ISDIR` | Operator | **RO** | Is the parameter a directory |
| `MAKEDIR` | Programmer | **Safe-Write** | Create a Directory |
| `MOVEfile` | Programmer | **Safe-Write** | Move a file to a different directory |
| `NVRAMCLEAR` | Programmer | **Destructive** | Clear NVRAM with zeros |
| `NVRAMGET` | Operator | **RO** | Retrieve contents of NVRAM from the system |
| `NVRAMPUT` | Programmer | **Safe-Write** | Send contents of NVRAM to the system |
| `REMOVEDIR` | Programmer | **Destructive** | Remove a Directory |
| `RMTRANSfer` | Programmer | **Safe-Write** | Transfer a project to/from removable media |
| `TYPE` | Operator | **RO** | Display file contents |
| `XGETfile` | Operator | **RO** | Use XMODEM to transfer file from ROM |
| `XPUTfile` | Programmer | **Safe-Write** | Use XMODEM to transfer file to ROM |

---

## 2. 3-Series `HIDHELP` & Undocumented Power-User Commands

Omitted from standard `HELP ALL` on 3-Series; exposed via `HIDHELP` / `HIDHELP ALL` or direct `<cmd> ?`:

| Command & Syntax | Visibility | Safety | Description |
|---|---|---|---|
| `HIDHELP [ALL \| <cmd>]` | Hidden | **RO** | Master hidden-help listing (100+ internal, Toolbox-scraping & diagnostic commands omitted from `HELP ALL`). |
| `APPSTAT` / `APPSTATS [-P:<slot\|ALL>]` | HIDHELP | **RO** | Lists running program slots, PIDs, execution state, and memory metrics. |
| `PROGCOMMENTS[:<slot>]` | HIDHELP | **RO** | Prints compiled program header, friendly name, compile timestamp, DeviceDB version, and source path. |
| `PROGLOAD -P:<slot\|ALL> [-N] [-D] [-X] [-C]` | HIDHELP | **Destructive** | Loads `.lpz`/`.cpz` into `<slot>` (`-N` keeps IP table, `-D` register only, `-X` skip compat check, `-C` clear module persistent data). |
| `DBGSIGNAL[:<slot>] {RESET \| ALL ON\|OFF\|SYNC\|SHOW \| TIME ON\|OFF \| <sig> ON\|OFF\|SYNC\|SHOW\|IGNORE ON\|OFF}` | HIDHELP | **Safe-Write** | Controls SIMPL signal debugger stream. Always run `DBGSIGNAL:<slot> RESET`, `TIME OFF`, `ALL OFF` to clear stuck sessions! |
| `THREADPOOLINFO[:<slot>]` | HIDHELP | **RO** | Prints SIMPL+/SIMPL# thread pool counts (active, max, queued callbacks) to diagnose starvation/deadlocks. |
| `ROUTESYMSTAT [-C:<ControlId>] [-E:<EquipId>]` | HIDHELP | **RO** | Prints active Control/Equipment Crosspoint (`CCROSS`/`ECROSS`) connections inside the loaded SIMPL program. |
| `SPLUSDBGTX [ON \| OFF]` / `SPLUSDBGRX [ON \| OFF]` | HIDHELP | **Safe-Write** | Streams outbound/inbound SIMPL+ signal transitions to console (high verbosity — disable after capture). |
| `SSHARPAPPDEBUG [ON \| OFF \| keepalive]` | HIDHELP | **Safe-Write** | Enables SIMPL# / SIMPL# Pro remote debugger attachment (`splusmanagerapp.exe`). |
| `TASKSTAT [pipe \| sem]` | HIDHELP | **RO** | Lists OS/RTOS tasks, per-task CPU usage, pipes (`pipe`), and semaphores (`sem`). |
| `CPULOAD` / `CPUOVERLOAD [ON \| OFF]` | HIDHELP | **RO** / **Safe-Write** | Displays processor CPU utilization or toggles overload reporting. |
| `HEAPFREE` | HIDHELP | **RO** | Reports dynamic heap memory statistics / fragmentation (3-Series WinCE). |
| `SYSMON [? \| MINMAX \| ENABLE \| DISABLE \| ID STATS \| TIMING <sec>]` | HIDHELP | **RO** / **Safe-Write** | Internal System Monitor for CPU, task min/max times, heap, and Cresnet bus counters. |
| `SHOWEXTRA [ON \| OFF]` | HIDHELP | **Safe-Write** | Short alias for `SHOWEXTRAERRORS`; logs verbose background exception/drop diagnostics. |
| `CONSOLESTATS` | HIDHELP | **RO** | Reports active console connections, terminal sessions, and console I/O buffer utilization. |
| `CIPSTAT` | HIDHELP | **RO** | Prints Crestron Internet Protocol (CIP) packet statistics and heartbeat failure metrics. |
| `RCON [cresnet] <hexID\|slot decSlot> <cmd>` | HIDHELP | **Destructive** | Remote Console passthrough to a downstream Cresnet ID, DM endpoint, or chassis slot (risk depends on nested command). |
| `RFRCON <rfid> <cmd>` | HIDHELP | **Destructive** | Remote Console passthrough over infiNET EX / ER wireless mesh to RF ID `<rfid>`. |
| `PASSTHRU <CRESnet\|ETHERnet\|SLOT\|COM\|IR\|232>` | HIDHELP | **Destructive** | Opens a raw bidirectional passthrough tunnel to a bus or port (can preempt program I/O). |
| `SETCRESNETIDBYPPN <HexNetID> <TSID \| ALL>` | Hidden | **Safe-Write** | Reassigns a Cresnet NetID (`03`–`FE`) directly by hardware TSID without Toolbox GUI. |
| `DMHELP` / `REPORTDMNET` / `DUMPDMIPCO` / `DUMPDMROUTE` | HIDHELP | **RO** | DigitalMedia/DMPS subsystem help, DMNet topology, internal DM IP config, and raw hardware AV matrix routes. |
| `PUF <path> [ALL\|LIST\|ANALYSIS] [-v] [-k]` / `PUF -results` / `PUF -log` | HIDHELP | **Destructive** (`-results`/`-log` **RO**) | Runs `.puf` firmware package updates or inspects last update results/logs. |
| `ENABLEPROGRAMCMD` / `DISABLEPROGRAMCMD` | Hidden | **Safe-Write** | Enables/disables Program 0 console command routing. |
| `PWDRECOVERMODE [ON \| OFF]` | Hidden | **Safe-Write** | Controls hardware `SW-R` password recovery mechanism. |
| `CIPCIPHER [STRONG \| ALL]` | Hidden | **RO** / **Safe-Write** | Views or sets CIP client TLS cipher policy. |
| `MORECOWBELL` | Hidden | **RO** | Legacy DM/DMPS Easter egg (`"That's enough cowbell for now."`). |

---

## 3. Crestron Toolbox Power-User Commands (`CMVPTLib32.dll` & `Devices.rzinis`)

Exact console templates sent by Windows Crestron Toolbox across 3-Series/4-Series processors, DM, RF, and DALI gateways:

| Command Template | Provenance | Safety | Purpose |
|---|---|---|---|
| `err plogcurrent` / `err plogprevious` / `err sys` | `Devices.rzinis` | **RO** | Flash-backed Persistent Logs (`PLOG`) for current/previous boot cycles (survive reboots; Toolbox default over bare `ERRLOG`). |
| `ipt -t` / `ipt -P:<slot> -t` / `mipt -t` | `Devices.rzinis` | **RO** | Tabular IP Table and Master IP Table output (`ipt -p:all -c` clears all entries — **Destructive**). |
| `ver -v` / `diffver -d` | `CMVPTLib32.dll` / `Devices.rzinis` | **RO** | Verbose firmware/FPGA/OS/runtime details and PUF version diff. |
| `progprocinfo -P:<slot>` / `proguptime:<slot>` / `PROGREGISTER [-P:<slot>] [-U]` | `Devices.rzinis` | **RO** / **Safe-Write** (`-U`) | Per-slot process info, uptime, and program registration list/unregister. |
| `killprog -P:<slot>` / `stopprog -P:<slot>` | `Devices.rzinis` | **Destructive** | `stopprog` halts program cleanly; `killprog` terminates **and wipes program data directory**. |
| `udir [/CRC]` / `dirinfo <path>` / `showstore` / `quota` / `compact` | `CMVPTLib32.dll` | **RO** (`compact` **Safe-Write**) | Directory listing with CRC checksums, storage quotas, and flash compaction. |
| `autodiscovery query tableformat` | `CMVPTLib32.dll` | **RO** | Structured LAN Crestron device discovery table. |
| `joinmonitorslot [0x<slot> <opts> \| stop all]` / `joinsetdigital` / `joinsetserial` | `CMVPTLib32.dll` | **Safe-Write** | Low-level slot join monitor and digital/serial stimulus templates. |
| `sshserver adduserkey -n:<u1> -k:<key>` / `listuserkey` / `remuserkey` / `keyexchange -a:dhgex256` | `CMVPTLib32.dll` | **Destructive** / **RO** | SSH authorized-key management and KEX algorithm configuration. |
| `SSLVerify -T:<type> -X:<x> -C:<c> -S:<s> [-H:<h>]` / `ocsp [-l:<lvl>]` | `CMVPTLib32.dll` | **Safe-Write** | Granular SSL certificate verification and OCSP checking. |
| `privatenetconfig [-m:0 \| -m:1 -s:<id>]` / `setsingleipmode [-m:<n>]` | `CMVPTLib32.dll` | **RO** / **Safe-Write** | Private network / VLAN / single-IP mode configuration (DMPS/DM/Control Subnet). |
| `userpat <args>` / `userpatconfig` / `userpatlist` / `userunpat <n>` | `CMVPTLib32.dll` / `Devices.rzinis` | **RO** (`userpatlist`) / **Safe-Write** | Custom Port Address Translation (PAT) rules on N-series routers. |
| `reportgwtable device` / `reportgwtable route` / `reporttable all n` | `Devices.rzinis` | **RO** | infiNET EX wireless gateway device table, routing table, and neighbor table. |
| `rfchannel ?` / `sgchannel ?` / `mtorr enable\|disable\|oneshot` | `CMVPTLib32.dll` / `Devices.rzinis` | **RO** / **Safe-Write** | infiNET EX / Sub-G channel info and mesh routing update (`mtorr`). |
| `rcon slot <id> ver -v` / `passto slot <id>` / `passto ether <hex>` | `CMVPTLib32.dll` / `Devices.rzinis` | **Safe-Write** | Slot/chassis version inspection and interactive passthrough. |
| `xioedgeserveraddr` / `hydrogenenable [on\|off]` | `CMVPTLib32.dll` | **RO** / **Safe-Write** | XiO Cloud (Hydrogen) edge server address and agent toggle. |
| `readbalcfg` / `flashbalbyaddr` / `DALIChangeAddr` / `daliaddrclr` / `DALIResetByAddr` / `DALIRandomize` | `CMVPTLib32.dll` | **RO** / **Destructive** | DALI lighting ballast config, locate flash, addressing, and factory address wipe. |
| `sudo -SN:crsuperuser -SP:<pw> SETSECUREMODE\|blockmacvendor\|maca` | `CMVPTLib32.dll` | **Destructive** | Crestron superuser-gated security mode, MAC vendor filter, and MAC address override. |
| `YouNeverSawThisCommand` | `CMVPTLib32.dll` | **Safe-Write** | Internal Toolbox probe/sentinel string compiled into `CMVPTLib32.dll`. |

---

## 4. Verified Non-Commands / Community Myths (Do Not Hallucinate)

| Non-Existent Term | Actual Crestron Command / Mechanism |
|---|---|
| `ENGMODE` / `ENGINEERING` | `HIDHELP ALL`, `ENABLEPROGRAMCMD`, `SHOWEXTRA ON` |
| `CIPDEBUG` | `CIPSTAT`, `IPT -P:ALL -T`, `WHO`, `SHOWEXTRA ON`, `SPLUSDBGTX`/`SPLUSDBGRX` |
| `MEMUSAGE` / `FLASHUSAGE` | `RAMFREE`, `FREE`, `HEAPFREE`, `SYSMON`, `DIR`, `showstore` |
| `COREDUMP` / `CRASHDUMP` / `SETAPPDEBUG` | `ERR PLOGCURRENT`, `ERR PLOGPREVIOUS`, `ERR SYS`, `SSHARPAPPDEBUG ON` |
| `ROUTES` | `ROUTESYMSTAT` (crosspoints), `DUMPDMROUTE` (DM), `IPCONFIG`, `NETSTAT` (`IPROUTE`/`ROUTEPRINT` on 4-Series) |
| `GC` | Managed in SIMPL# Pro via `CrestronEnvironment.GC`; monitor with `RAMFREE` |
| `BYPASS` / `LOCKDOWN` / `SERVICEMODE` / `DEVMODE` | `INITIALIZE` + `RESTORE`, `ISOLATENETWORKS ON`, `PWDRECOVERMODE`, XiO Cloud policies |
| `CRESNETPOWER` / `CRESNETDIAG` / `PINGCRESNET` | `REPORTCRESNET`, `SETCRESNETIDBYPPN`, hardware `C2N-ANLZ` |
