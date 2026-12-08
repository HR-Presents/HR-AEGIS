"""Conservative public network destination validation."""

import ipaddress


def require_public_address(address):
    ip = ipaddress.ip_address(address)

    if isinstance(ip, ipaddress.IPv6Address):
        if (
            ip.ipv4_mapped is not None
            or ip.sixtofour is not None
            or ip.teredo is not None
            or ip.scope_id is not None
            or ip in ipaddress.ip_network("64:ff9b::/96")
            or ip in ipaddress.ip_network("64:ff9b:1::/48")
        ):
            raise PermissionError(
                "IPv6 transition address blocked"
            )

    if (
        not ip.is_global
        or ip.is_multicast
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_unspecified
        or ip.is_private
    ):
        raise PermissionError(
            "Non-public network address blocked"
        )

    return str(ip)
