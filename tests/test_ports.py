from __future__ import annotations

from lan_scan.ports import ALL_PORTS, COMMON_PORTS, PORT_SERVICES, port_service, remaining_ports


def test_common_ports_are_unique_and_include_required_services() -> None:
    assert len(COMMON_PORTS) == len(set(COMMON_PORTS))
    assert COMMON_PORTS[:6] == (62078, 445, 22, 5000, 80, 8080)
    required = {
        22,
        80,
        443,
        2375,
        2376,
        3000,
        5001,
        8006,
        8080,
        8123,
        9000,
        9090,
        9443,
        10000,
    }
    assert required.issubset(COMMON_PORTS)
    assert set(COMMON_PORTS).issubset(PORT_SERVICES)


def test_all_ports_and_remaining_ports_cover_full_tcp_range() -> None:
    remaining = remaining_ports()

    assert ALL_PORTS == tuple(range(1, 65536))
    assert len(remaining) == 65535 - len(COMMON_PORTS)
    assert set(COMMON_PORTS).isdisjoint(remaining)
    assert remaining == tuple(sorted(remaining))
    assert remaining[0] == 1
    assert remaining[-1] == 65535


def test_port_service_returns_known_label_or_tcp() -> None:
    assert port_service(22) == "SSH"
    assert port_service(9000) == "Portainer / SonarQube"
    assert port_service(65534) == "TCP"
