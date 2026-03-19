from pentest_ai.tools.nmap_scan import _parse_nmap_ports, _enrich_ports_with_vuln_hints


def test_parse_simple_nmap_output() -> None:
    sample = """\
PORT     STATE SERVICE VERSION
22/tcp   open  ssh     OpenSSH 8.2p1 Ubuntu 4ubuntu0.5
80/tcp   open  http    Apache httpd 2.4.41 ((Ubuntu))

Service detection performed. Please report any incorrect results.
"""
    ports = _parse_nmap_ports(sample)
    assert len(ports) == 2
    assert ports[0]["port"] == 22
    assert ports[0]["service"] == "ssh"

    enriched = _enrich_ports_with_vuln_hints(ports)
    assert enriched[0]["vuln_hints"]

