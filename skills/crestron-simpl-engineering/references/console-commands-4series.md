# Crestron 4-Series Console Command Reference (Linux OS & 3-Series Diff)

> **Provenance:** Live-harvested on physical **CP4-R** (`v2.8000.00057`, Linux 4-Series) — **183 OS commands** in `HELP ALL`, **25 `HELP BACNET`** + **3 `HELP CRESTIMERENG`** omitted from `HELP ALL`, plus **43 live-verified hidden OS commands** answering `<cmd> ?` despite being absent from BOTH `HELP ALL` and `HIDHELP ALL` — cross-referenced against the 4-Series `a_console` binary, Toolbox, and 3-Series CP3N (`v1.8001.6346.26002`).
> **Companion docs:** For 3-Series commands & Toolbox templates, see [console-commands-3series.md](console-commands-3series.md). For Crestron Home (`CH` / `PYNG` / C-Wolf `(*)` commands running in `Prog0` on CP4-R/MC4-R/DIN-AP4-R), see `crestron-home-engineering` → `references/console-commands-crestron-home.md`.

## Critical 4-Series Behavioral Gotchas

1. **`HIDHELP ALL` is aliased/sanitized to `HELP ALL` on 4-Series (`v2.8000.00057`):** Running `HIDHELP`, `HIDHELPALL`, or `HIDHELP ALL` returns the **exact same output** as `HELP` / `HELP ALL` (`HIDHELP ?` literally prints `HELP [...]`). However, **40+ hidden OS commands remain live** and answer `<cmd> ?` (see Section 3 below).
2. **`HELP BACNET` (25) and `HELP CRESTIMERENG` (3) are OMITTED from `HELP ALL`:** Even though `HELP` states `HELP ALL will display a list of all commands`, those 28 commands only appear when querying their specific category.
3. **4-Series Linux SSH `exec` unquoted `*` globbing gotcha:** Sending an unquoted wildcard over non-interactive SSH `exec` (e.g., `HELP *`) is expanded by the Linux shell to `/` root directory entries (`BIN boot data dev etc ...`). Use an interactive PTY shell or avoid unquoted `*` over SSH `exec`.
4. **Control Subnet boot socket race:** On 4-Series Control Subnet models (`CP4N`, `AV4`, `PRO4`), programs can start before the internal Linux router finishes bringing up interfaces — enable `STARTPROGAFTERROUTER ON` when programs bind early sockets.
5. **POSIX paths & runtime:** 4-Series uses `/simpl/app01/`..`/simpl/app10/`, `/firmware/`, `/user/Data/`, runs Mono + `.NET` (inspect with `VER -V`), and enforces `AUTH ON` / TLS 1.2+ on modern firmware.

---

## 1. Complete Live 4-Series OS `HELP ALL` Catalog (183 OS Commands — CP4-R `v2.8000.00057`)

> *(Excludes the 80 Crestron Home `(*)` C-Wolf program commands, documented separately in `crestron-home-engineering/references/console-commands-crestron-home.md`.)*

### System Info, Time, Licensing, Cloud & Recovery (22)

| Command | Access | Safety | Description |
|---|---|---|---|
| `BYE` | Operator | **RO** | Close user session |
| `CARDS` | Operator | **RO** | Display Cards Detected in System |
| `CONCIERGe` | Operator | **Safe-Write** | Concierge Services |
| `ECHo` | Operator | **Safe-Write** | Enable/disable character echoing |
| `ENABLEFEature` | Administrator | **Safe-Write** | Enable Disable features |
| `FORCEDREBOOT` | Operator | **Destructive** | Forces system reboot |
| `GETCODE` | Operator | **RO** | Retrieve code needed for eControl2 activation |
| `HELP` | Operator | **RO** | Display help screens |
| `HKRESTOREFACTORY` | Administrator | **Destructive** | Restore bridge to factory default |
| `INFO` | Operator | **RO** | Print Software Capabilities |
| `LOGOFF` | Operator | **RO** | Logoff current user |
| `REBOOT` | Operator | **Destructive** | Reboot the device |
| `RESTORe` | Administrator | **Destructive** | Restore factory defaults |
| `SHOWHW` | Operator | **RO** | Display hardware configuration |
| `SNTP` | Administrator | **Safe-Write** | Configure network time synchronization |
| `SYSTEMREADY` | Programmer | **RO** | Display the system ready status |
| `TIMEdate` | Programmer | **Safe-Write** | Get the time and date |
| `TIMEZone` | Administrator | **Safe-Write** | Get/Set the timezone |
| `UPGRADERESULTS` | Operator | **RO** | Print results of last upgrade command |
| `UPTIME` | Operator | **RO** | Display the time the system is running |
| `VERsion` | Operator | **RO** | Print version to console |
| `WHOAmi` | Operator | **RO** | Display current user's identity |

### Program, SIMPL, SIMPL+ & SIMPL# Pro (1)

| Command | Access | Safety | Description |
|---|---|---|---|
| `DISABLEREBOOTOFprog0` | Operator | **Safe-Write** | Disables repeated reboot of Prog00 |

### Network, Routing, Control Subnet & Web Server (34)

| Command | Access | Safety | Description |
|---|---|---|---|
| `ADDDns` | Administrator | **Safe-Write** | Add an entry to DNS server List |
| `ADDHOSTS` | Administrator | **Safe-Write** | Add hosts entries |
| `AUTONegotiate` | Administrator | **Safe-Write** | Set Ethernet Auto Negotiation |
| `CLOUDPROXYAUTH` | Administrator | **Safe-Write** | Sets the authentication method for connecting to a proxy |
| `CLOUDPROXYURL` | Administrator | **Safe-Write** | Sets the url of the proxy used to make requests |
| `DEFRouter` | Administrator | **Safe-Write** | Set default router |
| `DHCP` | Administrator | **Safe-Write** | Control dynamic IP addressing |
| `DHCPEx` | Administrator | **Safe-Write** | Control dynamic IP addressing |
| `DHCPOpt` | Administrator | **Safe-Write** | Use FQDN in DHCP Discover Request |
| `DOMAinname` | Administrator | **Safe-Write** | Set domain name |
| `DOMAINNAMEEx` | Administrator | **Safe-Write** | Set domain name |
| `HOSTname` | Administrator | **Safe-Write** | Set hostname |
| `ICMP` | Administrator | **Safe-Write** | Turn ON/OFF ICMP |
| `ICMPREDIRECT` | Administrator | **Safe-Write** | Enable/disable ICMP Redirect |
| `IPAddress` | Administrator | **Safe-Write** | Set IP address |
| `IPCONFIG` | Operator | **RO** | Display/Configure IP Settings |
| `IPMask` | Administrator | **Safe-Write** | Set IP subnet mask |
| `IPROUTE` | Operator | **RO** | Print Kernel IP routing table |
| `KILLSOCKET` | Administrator | **Destructive** | Close an active TCP console socket |
| `LISTDNS` | Operator | **RO** | Display the list of DNS servers |
| `LISTDNSEx` | Operator | **RO** | Display the list of DNS servers |
| `MDNS` | Administrator | **Safe-Write** | Change nsswitch mdns configuration |
| `MDNSRETURN` | Administrator | **Safe-Write** | Change nsswitch to return or not return on mdns NOTFOUND |
| `PING` | Operator | **RO** | Ping remote node |
| `PROXY` | Administrator | **Safe-Write** | Configure Proxy |
| `PROXYALLOW` | Administrator | **Safe-Write** | Setup list of hosts that need to use Proxy |
| `REMDns` | Administrator | **Safe-Write** | Remove an entry from DNS server List |
| `ROUTEADD` | Administrator | **Safe-Write** | Add a static IP route |
| `ROUTEDELete` | Administrator | **Safe-Write** | Delete a static IP route |
| `ROUTEPRINT` | Administrator | **RO** | Print Kernel IP routing table |
| `TESTDNS` | Operator | **RO** | Test DNS Server |
| `WEBPORT` | Administrator | **Safe-Write** | Set port number for Webserver. |
| `WEBSERVER` | Administrator | **Safe-Write** | Enable/disable Webserver |
| `WHO` | Administrator | **RO** | Generate a report of the Ethernet consoles |

### Security, Auth, Users, TLS/SSL, SSH & 802.1X (70)

| Command | Access | Safety | Description |
|---|---|---|---|
| `8021XAUthenticate` | Administrator | **Safe-Write** | Enable/Disable 802.1x Authentication. |
| `8021XDOMain` | Administrator | **Safe-Write** | Configure/View 802.1x Domain Name. |
| `8021XMEThod` | Administrator | **Safe-Write** | Configure/View EAP Method. |
| `8021XPASsword` | Administrator | **Safe-Write** | Configure 802.1x Password. |
| `8021XSENdpeapver` | Administrator | **Safe-Write** | Enable/Disable 802.1x Peap version reporting. |
| `8021XTRUStedcas` | Administrator | **RO** | Select/List 802.1x Trusted CA Certificates |
| `8021XUSERname` | Administrator | **Safe-Write** | Configure/View 802.1x User Name. |
| `8021XVALidateserver` | Administrator | **Safe-Write** | Require Validation Of 802.1x Authentication Server's Certificate. |
| `ADDBLOCKEDip` | Administrator | **Destructive** | Add an IP Address to the blocked list |
| `ADDDOMAINGroup` | Administrator | **Safe-Write** | Create a new domain group |
| `ADDGroup` | Administrator | **Safe-Write** | Create a new local group |
| `ADDLOCKEDUser` | Administrator | **Destructive** | Add user to the blocked list |
| `ADDPUBKEYTouser` | Administrator | **Destructive** | Add a public key to an existing user account |
| `ADDUSER` | Administrator | **Destructive** | Create a new local user |
| `ADDUSERTogroup` | Administrator | **Destructive** | Add an existing local or domain user to an existing local group |
| `ADLOGIN` | Administrator | **Safe-Write** | Active Directory Login |
| `ADLOGOUt` | Administrator | **Safe-Write** | Active Directory Logout |
| `AUDITLogging` | Administrator | **Safe-Write** | Display or Change the current audit logging operation. |
| `AUTHentication` | Administrator | **Destructive** | Authentication on/off |
| `CERTIFicate` | Administrator | **Safe-Write** | Add, Remove, List or View Certificates |
| `CLEARAUDITLOG` | Administrator | **Destructive** | Clear the audit log. |
| `CLEARCSAUTHENTICATION` | Administrator | **Destructive** | Clear Control System Authentication credentials. |
| `CREATECsr` | Administrator | **Safe-Write** | Generate a CSR. |
| `CWSANTICSRF` | Administrator | **Safe-Write** | Enables/disables Anti-csrf feature |
| `DELETEDOMAINGroup` | Administrator | **Destructive** | Delete an existing domain group |
| `DELETEGroup` | Administrator | **Destructive** | Delete an existing local group |
| `DELETEUser` | Administrator | **Destructive** | Delete an existing local user |
| `FIPSMode` | Administrator | **Destructive** | Display or change FIPS mode |
| `GETAUDITLOG` | Administrator | **RO** | Retrieve the audit log. |
| `GETPAsswordrule` | Administrator | **RO** | Display password rules |
| `JWTALLOWSELFSIGNEdconnection` | Administrator | **Safe-Write** | Whether to use Fusion end point with self-signed certificate |
| `JWTCSPALLOWurlstate` | Administrator | **Safe-Write** | Whether frame-ancestor directive of CSP allows a page from being loaded from if |
| `JWTPUBLICKEYSOUrce` | Administrator | **Safe-Write** | Add Public certificate server url |
| `JWTPUBLICKEYSTAtus` | Administrator | **RO** | Details of the public key source |
| `LISTBLOCKEDips` | Administrator | **RO** | List the blocked IP addresses |
| `LISTGROUPS` | Administrator | **RO** | List existing local groups |
| `LISTGROUPUsers` | Administrator | **RO** | List all existing (local and domain) users in an existing |
| `LISTLOCKEDUsers` | Administrator | **RO** | List blocked users |
| `LISTPUBKEYFromuser` | Administrator | **RO** | List existing public key from an existing user account |
| `LISTUSERS` | Administrator | **RO** | List of users authenicated on thus system |
| `LOGINSTAT` | Administrator | **Safe-Write** | Set time to count valid logins |
| `OCSP` | Administrator | **Safe-Write** | Display/Set OCSP configuration for SSL communication. |
| `PRINTAUDITLOG` | Administrator | **RO** | Print the audit log. |
| `REMBLOCKEDip` | Administrator | **Destructive** | Remove an IP Address from the blocked list |
| `REMLOCKEDUser` | Administrator | **Destructive** | Remove user from the blocked list |
| `REMOVEPUBKEYFromuser` | Administrator | **Destructive** | Remove an existing public key from an existing user account |
| `REMOVEUserfromgroup` | Administrator | **Destructive** | Remove an existing local or domain user from an existing local group |
| `RESETPassword` | Administrator | **Destructive** | Reset an existing local user's password |
| `SECURECIPport` | Programmer | **Safe-Write** | Set the secure (SSL) port number for CIP |
| `SECUREGatewaymode` | Administrator | **Safe-Write** | Set/Display secure gateway operation mode. |
| `SECUREWebport` | Administrator | **Safe-Write** | Set Secure(SSL) port number for Web. |
| `SECUREWEBSocketport` | Programmer | **Safe-Write** | Set secure Websocket port |
| `SETCIPCIPHERS` | Administrator | **Safe-Write** | Enable/Disable ciphers used by CIP for SSL connections. |
| `SETCSAUTHENTICATION` | Administrator | **Safe-Write** | Set Control System Authentication credentials. |
| `SETLOCKOUTTIME` | Administrator | **Safe-Write** | Set time that an IP is blocked from login |
| `SETLOGINAttempts` | Administrator | **Safe-Write** | Set the number of login attempts before blocking IP |
| `SETLogoffidletime` | Administrator | **Safe-Write** | Set idle time allowed before current user is automatically logged off |
| `SETPAsswordrule` | Administrator | **Safe-Write** | Set password rules |
| `SETUSERLOCKOUTTime` | Administrator | **Safe-Write** | Set time that a user is blocked from login |
| `SETUSERLOGINATtempts` | Administrator | **Safe-Write** | Set the number of login attempts before blocking User |
| `SSHPORt` | Administrator | **Safe-Write** | Enable/Disable and configure SSH port number |
| `SSHSERVer` | User | **Safe-Write** | Configure the SSH server and the public keys |
| `SSL` | Administrator | **Destructive** | Display/Set SSL type |
| `SSLVERIFY` | Administrator | **Safe-Write** | Display/Set SSL certificate verification. |
| `SUPPORTCIPSHA1Ciph` | Administrator | **Safe-Write** | Enable/Disable use of RSA-SHA1 ciphers. |
| `SUPPORTRSAAES128ciph` | Administrator | **Safe-Write** | Enable/Disable use of TLS_RSA_WITH_AES_128_CBC_SHA cipher. |
| `TLSVERsion` | Administrator | **Safe-Write** | Set the minimum TLS version. |
| `UPDATEPassword` | User | **Safe-Write** | Update current local user's password |
| `USERInformation` | Administrator | **RO** | Show access information for a specific user |
| `USERPAGEAUTH` | Administrator | **Safe-Write** | User page Authentication on/off |

### IP Table, CIP, Cresnet & Passthrough (10)

| Command | Access | Safety | Description |
|---|---|---|---|
| `ADDPeer` | Programmer | **Safe-Write** | Add a peer(slave) entry to IP table |
| `CIPPORT` | Programmer | **Safe-Write** | Set port number for CIP |
| `HEARTBEATtimeout` | Administrator | **Safe-Write** | Set TCP Socket Send Timeout value in Milliseconds |
| `IPTable` | Operator | **RO** | Display IP Table |
| `NUMNOHBRESPonsecnt` | Administrator | **Safe-Write** | Set maximum number of no response allowed for CIP Heartbeat Messaging |
| `PASSTO` | Operator | **Safe-Write** | Enter passto mode console<->device |
| `REMPeer` | Programmer | **Safe-Write** | Remove a peer(slave) entry to IP table |
| `REPORTCRESNET` | Operator | **RO** | Show all devices on the main cresnet leg |
| `SOCKETSendtimeout` | Administrator | **Safe-Write** | Set TCP Socket Send Timeout value in Milliseconds |
| `TCPKEEPALIVE` | Programmer | **Safe-Write** | Enable/disable TCP Keep Alive |

### Diagnostics, Logs, Memory & Toolbox Client (12)

| Command | Access | Safety | Description |
|---|---|---|---|
| `BROADcast` | Operator | **Safe-Write** | Enable Error Broadcast |
| `CLEARerr` | Operator | **Safe-Write** | Clears the current error log |
| `COREDUMPSLEEPtime` | Operator | **RO** | Display watchdog coredump sleep time (in seconds) |
| `ERRlog` | Operator | **RO** | Prints the current error log |
| `FREE` | Operator | **RO** | Show available file space |
| `NVRAMREBOOT` | Operator | **RO** | Print reboot information |
| `RAMFree` | Operator | **RO** | Show available RAM file space |
| `RMLOGerr` | Operator | **Safe-Write** | Enable logging errors to the file. |
| `SHOWEXtraerrors` | Operator | **RO** | Enables/disables Show Extra Command |
| `SYSLOG` | Operator | **Safe-Write** | Enable/disable system UI log. |
| `TASKSTAT` | Operator | **RO** | Lists applications in system |
| `TOP` | Operator | **RO** | Lists proceseses and threads in system |

### Filesystem, Storage, NVRAM & Auto-Update (34)

| Command | Access | Safety | Description |
|---|---|---|---|
| `AUCANCEL` | Administrator | **Safe-Write** | Cancel the auto update in progress. |
| `AUCHECKNOW` | Administrator | **Safe-Write** | Check for updates now. |
| `AUDEVCONNECTPASS` | Administrator | **Safe-Write** | Get/Set the password used by auto update to login to Crestron devices. |
| `AUDEVCONNECTUSER` | Administrator | **Safe-Write** | Get/Set the username used by auto update to login to Crestron devices. |
| `AUDISALLOWDOWNGRADE` | Administrator | **Safe-Write** | If ON will not allow Firmware downgrade else allow firmware downgrade. |
| `AUENABLE` | Administrator | **Safe-Write** | Enable/disable automatic updates. |
| `AUFORCEUPDATENOW` | Administrator | **Destructive** | Force updates now. |
| `AUMANIFESTURL` | Administrator | **Safe-Write** | Get or Set auto updater manifest URL. |
| `AUPASSWORD` | Administrator | **Safe-Write** | Get/Set the password used by auto update to login to the update server. |
| `AUPLUGINCATALOGURL` | Administrator | **Safe-Write** | Get or Set auto updater plugin catalog URL. |
| `AUPOLLINTERVAL` | Administrator | **Safe-Write** | Set how long to wait before checking for updates again. |
| `AUSTATUS` | Programmer | **RO** | Reports the auto update status. |
| `AUTIME` | Administrator | **Safe-Write** | Set a scheduled time for when to check for updates. |
| `AUUSERNAME` | Administrator | **Safe-Write** | Get/Set the username used by auto update to login to the update server. |
| `AUVERIFYSIGNATURE` | Administrator | **Safe-Write** | If ON perform firmware signature verification else no signature verification. |
| `CD` | Operator | **RO** | Change directory |
| `COPYfile` | Programmer | **Safe-Write** | Copy a file to a different directory |
| `DELete` | Programmer | **Destructive** | Remove File(s) |
| `DIR` | Operator | **RO** | List files and directories in current directory |
| `ERASE` | Programmer | **Destructive** | Remove file(s) |
| `FGETfile` | Programmer | **Safe-Write** | FTP file from a remote server |
| `FORMAT` | Operator | **Destructive** | Format removeable media |
| `FPUTfile` | Programmer | **Safe-Write** | FTP file to a remote server |
| `INITIALIZE` | Programmer | **Destructive** | Clear file system |
| `ISDIR` | Operator | **RO** | Is the parameter a directory |
| `MAKEDIR` | Programmer | **Safe-Write** | Create a Directory |
| `MOVEfile` | Programmer | **Safe-Write** | Move a file to a different directory |
| `NVRAMCLEAR` | Programmer | **Destructive** | Clear NVRAM with zeros |
| `NVRAMGET` | Operator | **RO** | Retrieve contents of NVRAM from the system |
| `NVRAMPUT` | Programmer | **Safe-Write** | Send contents of NVRAM to the system |
| `REMOVEDIR` | Programmer | **Destructive** | Remove a Directory |
| `TYPE` | Operator | **RO** | Display file contents |
| `XGETfile` | Operator | **RO** | Use XMODEM to transfer file from ROM |
| `XPUTfile` | Operator | **Safe-Write** | Use XMODEM to transfer file to ROM |

---

## 2. Documented Commands Omitted from `HELP ALL` (28 Commands)

### `HELP BACNET` (25 Commands)

| Command | Access | Safety | Description |
|---|---|---|---|
| `BACNETAUTODiscovery` | Administrator | **Safe-Write** | Disable/Enable Auto Discovery for remote devices/objects |
| `BACNETBDT` | Operator | **Safe-Write** | Write or read a BACnet Broadcast Distribution Table (BDT) |
| `BACNETDETECTOffline` | Operator | **Safe-Write** | Enable/Disable remote device offline detection |
| `BACNETDEVICediscovery` | Administrator | **Safe-Write** | Start/Stop Device Discovery . |
| `BACNETDEVicescantime` | Administrator | **Safe-Write** | Set remote device discovery time |
| `BACNETDIsablereadfwrite` | Administrator | **Safe-Write** | Disable/Enable the read request followed by write |
| `BACNETDISPLAYdiscovery` | Administrator | **RO** | Display discovery data. |
| `BACNETEnablebbmd` | Administrator | **Safe-Write** | Enables BBMD Functionality |
| `BACNETGETCUrrentload` | Administrator | **RO** | Displays the stack internal resources usage |
| `BACNETGETMEMusage` | Operator | **Safe-Write** | Get Current And Peak Memory Usage For BACnet Stack... |
| `BACNETGEtobjectcount` | Operator | **RO** | Display BACnet object count |
| `BACNETHostcovlist` | Operator | **RO** | Display list of COV subscriptions with the Host device |
| `BACNETHOSTCovsupport` | Administrator | **Safe-Write** | Enable/Disable COV support for the Host objects |
| `BACNETLIstobjectprop` | Operator | **RO** | List BACnet device/object properties. |
| `BACNETMAXapdutimeout` | Administrator | **Safe-Write** | Set maximum APDU Timeout for request retry |
| `BACNETNUmberofretries` | Administrator | **Safe-Write** | Set the maximum number of retries |
| `BACNETOBJECtdiscovery` | Administrator | **Safe-Write** | Start/Stop object discovery of remote device |
| `BACNETObjectlist` | Operator | **Safe-Write** | Lists Object Configured Via XML |
| `BACNETPRIorityforhostwp` | Administrator | **Safe-Write** | Set the write priority for the hosted objects |
| `BACNETRegasfd` | Administrator | **Safe-Write** | Registers 3 Series Control System As Foreign Device |
| `BACNETREMotecovlist` | Operator | **RO** | Display list of Host COV subscriptions with the Remote device |
| `BACNETREMOTECOVType` | Administrator | **Safe-Write** | Set COV type ((Un)Confirmed) for the remote objects |
| `BACNETREMOTEstatuslist` | Operator | **RO** | Display remote devices online/offline status |
| `BACNETSETBIndlimit` | Administrator | **Safe-Write** | Set the maximum remote device binding with the host device |
| `BACNETSETNEtworknum` | Administrator | **Safe-Write** | Set the Network Number |

### `HELP CRESTIMERENG` (3 Commands)

| Command | Access | Safety | Description |
|---|---|---|---|
| `CLEAREVents` | Administrator | **Safe-Write** | Clear application timer events |
| `LOCATION` | Programmer | **Safe-Write** | Location latitude, longitude and city country. |
| `TRIGGEREVents` | Programmer | **Safe-Write** | Trigger timer events for application id. |

---

## 3. Live-Verified Hidden 4-Series OS Commands (43 Hits Omitted from `HELP ALL` & `HIDHELP ALL`)

All entries below were live-probed with `<cmd> ?` on CP4-R (`v2.8000.00057`) and responded despite being absent from both `HELP ALL` and `HIDHELP ALL`:

| Command | Safety | Live `<cmd> ?` Syntax / Behavior |
|---|---|---|
| `APPDBGLVL` | **Safe-Write** | APPDBGLVL [FUNC_ID] [DEBUG LEVEL] ; no parameter - displays current application debug level ; FUNC_ID - Application module index |
| `APPSTAT` | **RO** | APPSTATS {-P:ALL \| -P:Specific Program Identifier} ; -P:  Dump app info for a specific program.   If not present, ALL assumed. |
| `APPSTATS` | **RO** | APPSTATS {-P:ALL \| -P:Specific Program Identifier} ; -P:  Dump app info for a specific program.   If not present, ALL assumed. |
| `ARPPROBE` | **Safe-Write** | ARPPROBE [AdapterIndex  [OFF \| ON]] ; no parameter - displays current setting |
| `BLEMAC` | **RO** | This feature not available on this product |
| `BLUETOOTH` | **Safe-Write** | Get or Set some parameter ; BLUETOOTH [NAME] [value] ; NAME  - set the device name (max 8) |
| `CIPCIPHER` | **Safe-Write** | CIPCIPHER [STRONG/ALL] ; parameter - desired set of ciphers/algorithms the CIP client will use for encryption ; No parameter - displays current value |
| `CIPHER` | **Safe-Write** | CIPHER [STRONG/ALL] ; parameter - desired set of ciphers/algorithms SSH server will use for encryption ; No parameter - displays current value |
| `CIPHEREX` | **Safe-Write** | Error: Your user access prevents execution of this command.  Contact your administrator. |
| `CLOUDENABLE` | **Safe-Write** | CloudEnable [ON \| OFF] |
| `CPULOAD` | **RO** | CPULOAD ; no parameters needed |
| `CPUOVERLOAD` | **Safe-Write** | CPUOVERLOAD ON\|OFF |
| `DANTE` | **RO** | ERROR: No DANTE module, command not implemented |
| `DATASTORESTATUS` | **RO** | DATASTORESTATUS ; Gives Information on All data Store databases. |
| `DBGSIGNAL` | **Safe-Write** | DBGSIGNAL[:program#] {Parameters} ; program#: number of program to execute. (default=1) ; DBGSIGNAL RESET               - Turn off all debug flags (Global, Signal specific, and Ignore) |
| `DISABLEPROGRAMCMD` | **Safe-Write** | DISABLEPROGRAMCMD ; No parameter needed - Disable Program 0 Support ; Program 0 Command Support DISABLED. |
| `ENABLEPROGRAMCMD` | **Safe-Write** | ENABLEPROGRAMCMD ; No parameter needed - Enable Program 0 Support ; Program 0 Command Support DISABLED. |
| `ERR` | **RO** | ERRLOG {SYS \| PLOGCURRENT \| PLOGPREVIOUS \| PLOGALL \| NOTICE \| WARNING \| ERROR \| FATAL } ; No parameter:  Display the last 500 messages with Notice severity or greater ; SYS - Show the las... |
| `LOADIPTABLE` | **Destructive** | LOADIPTABLE -p:[AppId] [path]	Loads program specific DIP file from removable ; media to the internal \sys directory ; -P:Specific Program Identifier |
| `NETSTAT` | **RO** | NETSTAT ; The default is to displays all connections and listening ports. |
| `PASSTHRU` | **Destructive** | Valid options are: ; any number allowed as argument ; CRESnet - cresnet device |
| `PERSISTENTLOG` | **Safe-Write** | PersistentLog {ON \| OFF} ; ON - Start PersistentLog on system bootup ; OFF - Do not start PersistentLog on system bootup |
| `PROGCOMMENTS` | **RO** | PROGCOMMENTS[:program#] ; program#: number of program to execute. (default=1) ; No arguments necessary. |
| `PROGLOAD` | **Destructive** | PROGLOAD {-P:ALL \| -P:Specific Program Identifier} {-N} {-D} {-X} ; -P:  Load a specific program or ALL.  Must be specified. ; -N   If present, will not update the IP Table |
| `PROGREG` | **Safe-Write** | PROGREGISTER {-P:ALL \| -P:Specific Program Identifier} [-U] [-C:SSPDllName] ; -P:  (Un)Register the specified program or ALL ; -U:  if present, will unregister the program |
| `PROGREGISTER` | **Safe-Write** | PROGREGISTER {-P:ALL \| -P:Specific Program Identifier} [-U] [-C:SSPDllName] ; -P:  (Un)Register the specified program or ALL ; -U:  if present, will unregister the program |
| `PROGRESET` | **Destructive** | PROGRESET {-P:ALL \| -P:Specific Program Identifier} {-V} {-D} ; -P:  Reset a specific program or ALL.  If not present, ALL assumed.. ; -V:  Verbose reset. |
| `PUF` | **Destructive** | PUFexec path [options] [flags] ; path: path to the .puf file; \romdisk\user\system\ is the default folder. ; options: comma-separated list of the components to update or no option (empty)... |
| `PWDRECOVERMODE` | **Safe-Write** | PWDRECOVERMODE [ON \| OFF] ; ON - Allows authentication recovery mechanism . ; OFF - Disallows authentication recovery mechanism. |
| `PYNG` | **RO** | (silent / responds with no help text) |
| `RCON` | **Destructive** | rcon [cresnet] [hexID][.subslot hexSlot..]\|[slot decSlot] [command string] |
| `REMOTESYSLOG` | **Safe-Write** | REMOTESYSLOG [-S:] {-E:} {-A} [-I:address] [-P:port] {-T:protocol} {-V:ON\|OFF} ; -S:ON\|OFF  Enable or disable Remote System Error Logging ; -E:OK\|INFO\|NOTICE\|WARNING\|ERROR\|FATAL |
| `ROUTESYMSTAT` | **RO** | ROUTESYMSTAT displays crosspoint connections ; syntax: ROUTESYMSTAT [-C:ControlId] [-E:EquipId] ; Options: |
| `SETCRESNETIDBYPPN` | **Safe-Write** | Valid options are: ; Status if no arguments ; Syntax: SETCRESNETIDBYPPN [HEX cnet ID] [HEX 4-byte Address \| ALL ] |
| `SHOWARPTABLE` | **RO** | SHOWARPTABLE ; No parameters |
| `SHOWLICENSE` | **RO** | SHOWLICENSE - display list of licensed application(s). |
| `SHOWLICENSEEX` | **RO** | SHOWLICENSEEX - display list of licensed application(s). |
| `STOPPROG` | **Destructive** | STOPPROGRAM {-P:ALL \| -P:Specific Program Identifier} {-V} {-K} ; -P:  Stop a specific program or ALL.  If not present, ALL assumed.. ; -V:  Verbose shutdown. |
| `STOPPROGRAM` | **Destructive** | STOPPROGRAM {-P:ALL \| -P:Specific Program Identifier} {-V} {-K} ; -P:  Stop a specific program or ALL.  If not present, ALL assumed.. ; -V:  Verbose shutdown. |
| `SYSMON` | **Safe-Write** | Local commands affecting individual monitors ; xx [c\|d\|e\|f\|r\|s\|?] - show/flags/help specific monitors ; ? - show this monitor help |
| `SYSTEMKEY` | **RO** | SYSTEMKEY - display system key. |
| `TELNETPORT` | **Safe-Write** | TELNETPORT [OFF \| ON] ; No parameter - displays current setting |
| `THREADPOOLINFO` | **RO** | THREADPOOLINFO[:program#] ; View Thread Pool Information. ; No arguments necessary. |

---

## 4. 4-Series Linux, Control Subnet, Cloud / XiO & `a_console` Power-User Commands

Additional 4-Series commands (model-dependent on CP4N/AV4/PRO4, XiO-enabled firmware, or `a_console` binary internals — always check `<cmd> ?` on target model):

| Command & Syntax | Scope / Provenance | Safety | Purpose |
|---|---|---|---|
| `VER -V` | 4-Series OS | **RO** | Prints firmware, HW revision (V1/V2), and active **Mono / .NET** runtime versions. |
| `STARTPROGAFTERROUTER [ON \| OFF]` | 4-Series N-models (`CP4N`/`AV4`/`PRO4`) | **Safe-Write** | Delays program startup until Control Subnet Linux router finishes booting (fixes boot socket races). |
| `CSROUTERPREFIX [<IP/Prefix>]` / `CSINAUTOMODE [ON \| OFF]` | 4-Series N-models | **Safe-Write** | Configures Control Subnet IPv4 prefix or auto-addressing mode. |
| `DHCPLEASES` / `RESERVEDLEASES` / `SHOWPORTMAP` / `ADDPORTMAP` / `REMPORTMAP` | 4-Series N-models | **RO** / **Safe-Write** | Inspects Control Subnet DHCP leases and NAT port mappings. |
| `ISOLATENETWORKS [ON \| OFF]` | 4-Series N-models | **Destructive** | Isolates LAN from Control Subnet (blocks all LAN↔CS traffic & NAT port maps). |
| `WEBSERVER allowsharedsession <on\|off>` | 4-Series Web/CH5 | **Safe-Write** | Enables shared session cookies for external CH5 HTML5 Web XPanel dev servers. |
| `CREATECSR c:st:l:o:ou:cn:e [-i:<opt>] [-s:<SAN1,SAN2>]` | 4-Series OpenSSL | **Safe-Write** | Generates OpenSSL private key + CSR with SANs (`-s:`) in `/sys/request.csr`. |
| `ENABLEFEATURE <cloudclient\|rfgateway\|snmp> [on\|off]` | 4-Series / CH | **Safe-Write** | Disables unused cloud telemetry (`cloudclient off`), RF gateway, or SNMP for air-gapped hardening. |
| `HYDROGENENABLE [on\|off]` / `HYDROGENSTATUS` / `HYDROGENPROXYURL [<url>]` | XiO Cloud builds | **RO** / **Safe-Write** | Controls XiO Cloud (`Hydrogen`) agent, checks Azure IoT Hub registration, or sets outbound proxy. |
| `SNMP [enable\|disable]` / `SNMPMANAGER` / `SNMPTRAP` / `SNMPACCESS` | 4-Series enterprise builds | **Safe-Write** | Configures SNMP daemon, managers, traps, and ACLs. |
| `TCPDUMP` / `CLEARARPTABLE` / `DNSLOOKUP` / `KRBCONF` | `a_console` binary | **RO** / **Safe-Write** | Packet capture, ARP cache clear, DNS lookup, Kerberos config (model/privilege gated). |
| `BACKUPALL` / `BACKUPCONFIG` / `RECOVERALL` / `RECOVERCONFIG` / `FLIPIMAGE` | `a_console` binary | **Destructive** | Platform backup/recovery and A/B firmware image flip. |
| `DISABLEAUTHENTICATION` / `DELETEALLUSERS` / `FACTORY` / `WIPE` / `INITIALIZESUDO` / `WipeIPTable` | `a_console` binary | **Destructive** | High-impact security/factory commands — **never** run casually; hard-denied in InfinityBridge MCP. |
| `HOSTSHELL` / `NIOSCONSOLE` / `STM32CONSOLE` / `EngDebugMode` / `FactoryMode` / `SecureGovernmentMode` | `a_console` binary | **Destructive** | Low-level Linux/coprocessor shell and factory/government modes (factory/support gated). |

---

## 5. 3-Series vs 4-Series Diff Matrix

### High-Level Architecture & Count Summary

| Dimension | 3-Series (`CP3N v1.8001.6346.26002`) | 4-Series (`CP4-R v2.8000.00057`) |
|---|---|---|
| **OS / Runtime** | Windows CE + `.NET CF 3.5` | Embedded Linux + Mono / `.NET 6` (`VER -V`) |
| **Paths** | `\simpl\app01\`, `\cf0\`, `\rm\` | `/simpl/app01/`..`/simpl/app10/`, `/firmware/`, `/user/Data/` |
| **`HELP ALL` Total** | **219** (213 OS + 6 program `(*)`) | **263** (183 OS + 80 CH/C-Wolf `(*)`) + **28** (`BACNET` 25 + `CRESTIMERENG` 3) |
| **`HIDHELP ALL`** | Exposes 100+ hidden commands | **Aliased to `HELP ALL`**, but **43+** hidden OS commands still answer `<cmd> ?` |
| **Shared (`HELP ALL` ∩ `HELP ALL`)** | **155** | **155** |
| **Exclusive to 3-Series `HELP ALL`** | **64** (14 remain **hidden** on 4-Series) | — |
| **Exclusive to 4-Series OS `HELP ALL`** | — | **33** OS commands (excl. CH `(*)`) |

### 3-Series `HELP ALL` Commands That Still Exist as **Hidden** on 4-Series (14)

`CIPHER`, `DATASTORESTATus`, `LOADIPTABle`, `NETSTAT`, `PERSISTENTLOG`, `PROGREGister`, `PROGRESet`, `REMOTESYSlog`, `SHOWARPtable`, `SHOWLICENSE`, `SHOWLICENSEEX`, `STOPPROGram`, `SYSTEMKEY`, `TELNETport`.

### 3-Series-Only / Control-Subnet-Only / Legacy Commands Absent on CP4-R (50)

`ADDLICense`, `ADDMaster`, `ADDPOrtmap`, `APPLEHOMEKIT`, `AUTONEGot`, `BRIDGEDEBUG`, `CORE3XPANELWEB`, `CSINAutomode`, `CSPROJECTload`, `CSPROJECTRemove`, `CSROUTerprefix`, `DATASTOREDELete`, `DATASTOREEXPORT`, `DATASTOREIMPORt`, `DELLICense`, `DHCPLeases`, `ETHWdog`, `HKPAUSE`, `HKRESTORE`, `HKRESUME`, `ISOLATENETworks`, `JWTALLOWSELFSIGNEdconne`, `LISTACTIVEMODULES`, `LISTBLOCKEDip`, `LISTDOMAINGroups`, `MIPTable`, `NATENAble`, `NTLMAUthentication`, `REMMaster`, `REMOVETBCLIENT`, `REMPOrtmap`, `RESERVEDLeases`, `RMTRANSfer`, `ROUTERUPLOAD`, `ROUTERUPTIME`, `SETTBCLIENTCONNFRVR`, `SETTBCLIENTIPA`, `SETTBCLIENTNUMRETRY`, `SETTBCLIENTPORTNUM`, `SHOWPORTMAP`, `SPLUSTasks`, `SSDEBUGENABLE`, `STARTPROGAFTERROUTER`, `STARTTBCLIENT`, `STOPTBCLIENT`, `TRANSFERLICense`, `UPLOAD`, `WEBINIT`, `WEBLOGINDEFaultdomain`, `WEBSOCKETTOKEN`.

### 4-Series-Only OS Commands (33)

| Command | Access | Safety | Description |
|---|---|---|---|
| `ADDHOSTS` | Administrator | **Safe-Write** | Add hosts entries |
| `ADDPUBKEYTouser` | Administrator | **Destructive** | Add a public key to an existing user account |
| `AUDISALLOWDOWNGRADE` | Administrator | **Safe-Write** | If ON will not allow Firmware downgrade else allow firmware downgrade. |
| `AUTONegotiate` | Administrator | **Safe-Write** | Set Ethernet Auto Negotiation |
| `AUVERIFYSIGNATURE` | Administrator | **Safe-Write** | If ON perform firmware signature verification else no signature verification. |
| `CONCIERGe` | Operator | **Safe-Write** | Concierge Services |
| `COREDUMPSLEEPtime` | Operator | **RO** | Display watchdog coredump sleep time (in seconds) |
| `CREATECsr` | Administrator | **Safe-Write** | Generate a CSR. |
| `CWSANTICSRF` | Administrator | **Safe-Write** | Enables/disables Anti-csrf feature |
| `DHCPEx` | Administrator | **Safe-Write** | Control dynamic IP addressing |
| `DISABLEREBOOTOFprog0` | Operator | **Safe-Write** | Disables repeated reboot of Prog00 |
| `FIPSMode` | Administrator | **Destructive** | Display or change FIPS mode |
| `HKRESTOREFACTORY` | Administrator | **Destructive** | Restore bridge to factory default |
| `IPROUTE` | Operator | **RO** | Print Kernel IP routing table |
| `JWTALLOWSELFSIGNEdconnection` | Administrator | **Safe-Write** | Whether to use Fusion end point with self-signed certificate |
| `JWTCSPALLOWurlstate` | Administrator | **Safe-Write** | Whether frame-ancestor directive of CSP allows a page from being loaded from if |
| `LISTBLOCKEDips` | Administrator | **RO** | List the blocked IP addresses |
| `LISTDNSEx` | Operator | **RO** | Display the list of DNS servers |
| `LISTPUBKEYFromuser` | Administrator | **RO** | List existing public key from an existing user account |
| `LOGINSTAT` | Administrator | **Safe-Write** | Set time to count valid logins |
| `MDNS` | Administrator | **Safe-Write** | Change nsswitch mdns configuration |
| `MDNSRETURN` | Administrator | **Safe-Write** | Change nsswitch to return or not return on mdns NOTFOUND |
| `PROXY` | Administrator | **Safe-Write** | Configure Proxy |
| `PROXYALLOW` | Administrator | **Safe-Write** | Setup list of hosts that need to use Proxy |
| `REMOVEPUBKEYFromuser` | Administrator | **Destructive** | Remove an existing public key from an existing user account |
| `ROUTEADD` | Administrator | **Safe-Write** | Add a static IP route |
| `ROUTEDELete` | Administrator | **Safe-Write** | Delete a static IP route |
| `ROUTEPRINT` | Administrator | **RO** | Print Kernel IP routing table |
| `SYSLOG` | Operator | **Safe-Write** | Enable/disable system UI log. |
| `SYSTEMREADY` | Programmer | **RO** | Display the system ready status |
| `TASKSTAT` | Operator | **RO** | Lists applications in system |
| `TOP` | Operator | **RO** | Lists proceseses and threads in system |
| `UPGRADERESULTS` | Operator | **RO** | Print results of last upgrade command |
