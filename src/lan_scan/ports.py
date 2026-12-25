"""常见 TCP 端口优先级与全端口列表。"""

from __future__ import annotations

from typing import Final

# 顺序就是扫描优先级：先放设备识别端口，再放 SSH 备用端口、Docker/容器应用、
# 自托管 Web 面板、远程管理、数据库和网络设备端口。
COMMON_PORTS: Final[tuple[int, ...]] = (
    62078,  # Apple lockdownd
    445,  # SMB
    22,  # SSH
    5000,  # AirPlay / Synology DSM
    80,  # HTTP
    8080,  # HTTP / Web 面板 / Jenkins
    443,  # HTTPS
    2222,  # SSH 备用端口
    2375,  # Docker API
    2376,  # Docker API TLS
    2377,  # Docker Swarm
    7946,  # Docker Swarm 节点通信
    81,  # Nginx Proxy Manager
    3000,  # Grafana / Node.js Web 应用
    3001,  # Uptime Kuma / Gitea
    8000,  # Paperless / Web 面板
    8001,  # Web 面板
    8006,  # Proxmox VE
    8081,  # qBittorrent / Web 面板
    8088,  # Web 面板
    8090,  # Web 面板
    8123,  # Home Assistant
    8188,  # ComfyUI
    8443,  # HTTPS 管理面板
    888,  # 宝塔 phpMyAdmin
    8888,  # Jupyter / 宝塔面板
    9000,  # Portainer / SonarQube
    9001,  # MinIO Console / Portainer
    9090,  # Prometheus / Cockpit
    9091,  # Transmission
    9093,  # Alertmanager
    9443,  # Portainer HTTPS
    10000,  # Webmin
    2283,  # Immich
    5055,  # Overseerr
    8096,  # Jellyfin
    8920,  # Jellyfin HTTPS
    8929,  # GitLab
    8971,  # Frigate
    32400,  # Plex
    7860,  # Stable Diffusion WebUI
    8989,  # Sonarr
    7878,  # Radarr
    9696,  # Prowlarr
    8112,  # Deluge
    11434,  # Ollama
    5601,  # Kibana
    3389,  # RDP
    5985,  # WinRM HTTP
    5986,  # WinRM HTTPS
    5900,  # VNC
    5001,  # Synology DSM HTTPS
    21,  # FTP
    23,  # Telnet
    25,  # SMTP
    53,  # DNS
    110,  # POP3
    143,  # IMAP
    465,  # SMTPS
    587,  # SMTP Submission
    993,  # IMAPS
    995,  # POP3S
    135,  # MSRPC
    139,  # NetBIOS
    548,  # AFP
    631,  # IPP
    1433,  # Microsoft SQL Server
    1521,  # Oracle
    2049,  # NFS
    3306,  # MySQL / MariaDB
    5432,  # PostgreSQL
    6379,  # Redis
    9200,  # Elasticsearch
    11211,  # Memcached
    27017,  # MongoDB
    1883,  # MQTT
    1880,  # Node-RED
    8086,  # InfluxDB
    8500,  # Consul
    8200,  # HashiCorp Vault
    6443,  # Kubernetes API
    10250,  # Kubelet
    7681,  # ttyd
    8025,  # Mailpit
    50000,  # Jenkins Agent
    8291,  # MikroTik Winbox
    8728,  # MikroTik API
    8729,  # MikroTik API SSL
)

ALL_PORTS: Final[tuple[int, ...]] = tuple(range(1, 65536))

PORT_SERVICES: Final[dict[int, str]] = {
    21: "FTP",
    22: "SSH",
    23: "Telnet",
    25: "SMTP",
    53: "DNS",
    80: "HTTP",
    81: "Nginx Proxy Manager",
    110: "POP3",
    135: "MSRPC",
    139: "NetBIOS",
    143: "IMAP",
    443: "HTTPS",
    445: "SMB",
    465: "SMTPS",
    548: "AFP",
    587: "SMTP Submission",
    631: "IPP",
    993: "IMAPS",
    995: "POP3S",
    1433: "Microsoft SQL Server",
    1521: "Oracle",
    1880: "Node-RED",
    1883: "MQTT",
    2049: "NFS",
    2222: "SSH 备用端口",
    2283: "Immich",
    2375: "Docker API",
    2376: "Docker API TLS",
    2377: "Docker Swarm",
    3000: "Grafana / Web 应用",
    3001: "Uptime Kuma / Gitea",
    3306: "MySQL / MariaDB",
    3389: "RDP",
    5000: "AirPlay / Synology DSM / Docker Registry",
    5001: "Synology DSM HTTPS",
    5055: "Overseerr",
    5432: "PostgreSQL",
    5601: "Kibana",
    5900: "VNC",
    5985: "WinRM HTTP",
    5986: "WinRM HTTPS",
    6379: "Redis",
    6443: "Kubernetes API",
    7681: "ttyd",
    7860: "Stable Diffusion WebUI",
    7878: "Radarr",
    7946: "Docker Swarm",
    8000: "Paperless / Web 面板",
    8001: "Web 面板",
    8006: "Proxmox VE",
    8025: "Mailpit",
    8080: "HTTP / Web 面板",
    8081: "qBittorrent / Web 面板",
    8086: "InfluxDB",
    8088: "Web 面板",
    8090: "Web 面板",
    8096: "Jellyfin",
    8112: "Deluge",
    8123: "Home Assistant",
    8188: "ComfyUI",
    8200: "HashiCorp Vault",
    8291: "MikroTik Winbox",
    8443: "HTTPS 管理面板",
    8500: "Consul",
    8728: "MikroTik API",
    8729: "MikroTik API SSL",
    888: "宝塔 phpMyAdmin",
    8888: "Jupyter / 宝塔面板",
    8920: "Jellyfin HTTPS",
    8929: "GitLab",
    8971: "Frigate",
    8989: "Sonarr",
    9000: "Portainer / SonarQube",
    9001: "MinIO Console / Portainer",
    9090: "Prometheus / Cockpit",
    9091: "Transmission",
    9093: "Alertmanager",
    9200: "Elasticsearch",
    9443: "Portainer HTTPS",
    9696: "Prowlarr",
    10000: "Webmin",
    10250: "Kubelet",
    11211: "Memcached",
    11434: "Ollama",
    27017: "MongoDB",
    32400: "Plex",
    50000: "Jenkins Agent",
    62078: "Apple lockdownd",
}


def port_service(port: int) -> str:
    """返回端口的常见服务标签；未知端口返回 ``TCP``。"""
    return PORT_SERVICES.get(port, "TCP")


def remaining_ports() -> tuple[int, ...]:
    """返回未包含在常见端口列表中的端口，按数字升序排列。"""
    common = frozenset(COMMON_PORTS)
    return tuple(port for port in ALL_PORTS if port not in common)


__all__ = ["ALL_PORTS", "COMMON_PORTS", "PORT_SERVICES", "port_service", "remaining_ports"]
