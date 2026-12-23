# Pseudonymisation

Before the first commit every text file (code, CSV, JSON, logs, reports) was rewritten with these rules. Numbers
were not changed; only identifiers.

| Original | Replaced by |
|---|---|
| lab subnet (public university addresses) | `192.0.2.x` (RFC 5737 documentation range, last octet kept, so roles stay recognisable: `.95`/`.96` gateway NICs, `.117` AI server, `.126` router) |
| other university address (NTP server) | `198.51.100.10` |
| Tailscale addresses of the server and of the laptops | `100.64.0.1`, `100.64.0.2`, `100.64.0.3` |
| public addresses of the 5G hotspot | `203.0.113.1`, `203.0.113.2` |
| MAC addresses | `02:00:00:00:00:NN` (locally administered, consistent across files; Windows `-` style kept where used) |
| host names of the PCs | `server-pc`, `ZBOOK-PC`, `PATIENT-PC-2` |
| Windows domain of the server | `domain.example` |
| user names and user folders | `user`, `gwuser`, `C:\Users\user` |
| personal names, e-mail, project codename | removed or replaced by a role |

Private addresses (`10.x`, `172.16–31.x`, `192.168.x`, `169.254.x`) are left as they were: the gateway alias network
`10.66.1.0/24` (patient side) and `10.66.2.0/24` (server side) appears throughout the data.

Not affected: timestamps, sizes, statistics, SHA-256 hashes of the captures (computed on the original files).

The raw `.pcap` captures and the PDF reports are not published because they cannot be pseudonymised in the same way.
No patient took part in the measurements; the hand in the video is the operator's.
