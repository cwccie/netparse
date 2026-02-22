"""Shared test fixtures with realistic sample configurations."""

from __future__ import annotations

import pytest


@pytest.fixture
def cisco_ios_config() -> str:
    """Realistic Cisco IOS router configuration."""
    return """\
!
version 15.7
service timestamps debug datetime msec
service timestamps log datetime msec
service password-encryption
!
hostname CORE-RTR-01
!
boot-start-marker
boot-end-marker
!
enable secret 5 $1$abc$XYZ123
!
no aaa new-model
!
ip cef
no ip domain lookup
ip domain name example.com
!
interface Loopback0
 ip address 10.0.0.1 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description Uplink to Distribution
 ip address 192.168.1.1 255.255.255.252
 ip ospf 1 area 0
 duplex auto
 speed auto
 no shutdown
!
interface GigabitEthernet0/1
 description Server VLAN
 ip address 10.10.10.1 255.255.255.0
 ip ospf 1 area 1
 no shutdown
!
router ospf 1
 router-id 10.0.0.1
 log-adjacency-changes
 network 10.0.0.0 0.0.0.255 area 0
 network 10.10.10.0 0.0.0.255 area 1
 network 192.168.1.0 0.0.0.3 area 0
!
router bgp 65001
 bgp log-neighbor-changes
 neighbor 192.168.1.2 remote-as 65002
 address-family ipv4 unicast
  network 10.0.0.0 mask 255.255.0.0
  neighbor 192.168.1.2 activate
!
ip access-list extended MGMT-ACCESS
 permit tcp 10.0.0.0 0.0.255.255 any eq 22
 permit tcp 10.0.0.0 0.0.255.255 any eq 443
 deny ip any any log
!
ip route 0.0.0.0 0.0.0.0 192.168.1.2
!
line con 0
 logging synchronous
 login local
!
line vty 0 4
 access-class MGMT-ACCESS in
 transport input ssh
 login local
!
end
"""


@pytest.fixture
def cisco_ios_config_modified() -> str:
    """Modified version of the Cisco IOS config for diff testing."""
    return """\
!
version 15.7
service timestamps debug datetime msec
service timestamps log datetime msec
service password-encryption
!
hostname CORE-RTR-01
!
enable secret 5 $1$abc$XYZ123
!
no aaa new-model
!
ip cef
no ip domain lookup
ip domain name example.com
!
interface Loopback0
 ip address 10.0.0.1 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description Uplink to Distribution - PRIMARY
 ip address 192.168.1.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf cost 10
 duplex full
 speed 1000
 no shutdown
!
interface GigabitEthernet0/1
 description Server VLAN
 ip address 10.10.10.1 255.255.255.0
 ip ospf 1 area 1
 no shutdown
!
interface GigabitEthernet0/2
 description New DMZ Link
 ip address 172.16.0.1 255.255.255.0
 no shutdown
!
router ospf 1
 router-id 10.0.0.1
 log-adjacency-changes
 network 10.0.0.0 0.0.0.255 area 0
 network 10.10.10.0 0.0.0.255 area 1
 network 172.16.0.0 0.0.0.255 area 2
 network 192.168.1.0 0.0.0.3 area 0
!
router bgp 65001
 bgp log-neighbor-changes
 neighbor 192.168.1.2 remote-as 65002
 address-family ipv4 unicast
  network 10.0.0.0 mask 255.255.0.0
  neighbor 192.168.1.2 activate
!
ip access-list extended MGMT-ACCESS
 permit tcp 10.0.0.0 0.0.255.255 any eq 22
 permit tcp 10.0.0.0 0.0.255.255 any eq 443
 permit tcp 172.16.0.0 0.0.0.255 any eq 22
 deny ip any any log
!
ip route 0.0.0.0 0.0.0.0 192.168.1.2
!
line con 0
 logging synchronous
 login local
!
line vty 0 4
 access-class MGMT-ACCESS in
 transport input ssh
 login local
!
end
"""


@pytest.fixture
def junos_config() -> str:
    """Realistic JunOS router configuration."""
    return """\
system {
    host-name edge-rtr-01;
    domain-name example.com;
    time-zone America/Chicago;
    root-authentication {
        encrypted-password "$6$abc123";
    }
    name-server {
        8.8.8.8;
        8.8.4.4;
    }
    services {
        ssh {
            protocol-version v2;
        }
        netconf {
            ssh;
        }
    }
    syslog {
        file messages {
            any notice;
            authorization info;
        }
    }
}
interfaces {
    ge-0/0/0 {
        description "Uplink to Core";
        unit 0 {
            family inet {
                address 10.1.1.1/30;
            }
        }
    }
    ge-0/0/1 {
        description "Server Network";
        unit 0 {
            family inet {
                address 10.10.10.1/24;
            }
        }
    }
    lo0 {
        unit 0 {
            family inet {
                address 10.0.0.1/32;
            }
        }
    }
}
routing-options {
    router-id 10.0.0.1;
    autonomous-system 65001;
    static {
        route 0.0.0.0/0 next-hop 10.1.1.2;
    }
}
protocols {
    ospf {
        area 0.0.0.0 {
            interface ge-0/0/0.0;
            interface lo0.0 {
                passive;
            }
        }
        area 0.0.0.1 {
            interface ge-0/0/1.0;
        }
    }
    bgp {
        group external {
            type external;
            peer-as 65002;
            neighbor 10.1.1.2;
        }
    }
}
firewall {
    filter mgmt-access {
        term allow-ssh {
            from {
                source-address 10.0.0.0/16;
                protocol tcp;
                destination-port ssh;
            }
            then accept;
        }
        term deny-all {
            then {
                discard;
            }
        }
    }
}
"""


@pytest.fixture
def junos_config_modified() -> str:
    """Modified version of the JunOS config for diff testing."""
    return """\
system {
    host-name edge-rtr-01;
    domain-name example.com;
    time-zone America/Chicago;
    root-authentication {
        encrypted-password "$6$newpass456";
    }
    name-server {
        8.8.8.8;
        1.1.1.1;
    }
    services {
        ssh {
            protocol-version v2;
            rate-limit 5;
        }
        netconf {
            ssh;
        }
    }
    syslog {
        file messages {
            any notice;
            authorization info;
        }
    }
}
interfaces {
    ge-0/0/0 {
        description "Uplink to Core";
        unit 0 {
            family inet {
                address 10.1.1.1/30;
            }
        }
    }
    ge-0/0/1 {
        description "Server Network";
        unit 0 {
            family inet {
                address 10.10.10.1/24;
            }
        }
    }
    ge-0/0/2 {
        description "New DMZ";
        unit 0 {
            family inet {
                address 172.16.0.1/24;
            }
        }
    }
    lo0 {
        unit 0 {
            family inet {
                address 10.0.0.1/32;
            }
        }
    }
}
protocols {
    ospf {
        area 0.0.0.0 {
            interface ge-0/0/0.0;
            interface lo0.0 {
                passive;
            }
        }
        area 0.0.0.1 {
            interface ge-0/0/1.0;
        }
    }
    bgp {
        group external {
            type external;
            peer-as 65002;
            neighbor 10.1.1.2;
        }
    }
}
firewall {
    filter mgmt-access {
        term allow-ssh {
            from {
                source-address 10.0.0.0/16;
                protocol tcp;
                destination-port ssh;
            }
            then accept;
        }
        term allow-https {
            from {
                source-address 10.0.0.0/16;
                protocol tcp;
                destination-port https;
            }
            then accept;
        }
        term deny-all {
            then {
                discard;
            }
        }
    }
}
"""


@pytest.fixture
def arista_eos_config() -> str:
    """Realistic Arista EOS switch configuration."""
    return """\
! Arista EOS Configuration
!
hostname LEAF-SW-01
!
spanning-tree mode mstp
!
no aaa root
!
vrf instance MGMT
!
interface Ethernet1
 description Spine Uplink 1
 no switchport
 ip address 10.1.1.1/31
!
interface Ethernet2
 description Spine Uplink 2
 no switchport
 ip address 10.1.2.1/31
!
interface Loopback0
 ip address 10.0.0.101/32
!
interface Vxlan1
 vxlan source-interface Loopback0
 vxlan udp-port 4789
 vxlan vlan 100 vni 10100
!
interface Management1
 vrf MGMT
 ip address 192.168.100.101/24
!
ip routing
ip routing vrf MGMT
!
router bgp 65101
 router-id 10.0.0.101
 neighbor SPINE peer group
 neighbor SPINE remote-as 65001
 neighbor 10.1.1.0 peer group SPINE
 neighbor 10.1.2.0 peer group SPINE
 redistribute connected
!
management api http-commands
 no shutdown
 vrf MGMT
  no shutdown
!
management ssh
 vrf MGMT
!
end
"""


@pytest.fixture
def arista_eos_config_modified() -> str:
    """Modified version of the Arista EOS config for diff testing."""
    return """\
! Arista EOS Configuration
!
hostname LEAF-SW-01
!
spanning-tree mode mstp
!
no aaa root
!
vrf instance MGMT
!
vrf instance PROD
!
interface Ethernet1
 description Spine Uplink 1
 no switchport
 ip address 10.1.1.1/31
 mtu 9214
!
interface Ethernet2
 description Spine Uplink 2
 no switchport
 ip address 10.1.2.1/31
 mtu 9214
!
interface Ethernet3
 description New Server Port
 switchport access vlan 100
!
interface Loopback0
 ip address 10.0.0.101/32
!
interface Vxlan1
 vxlan source-interface Loopback0
 vxlan udp-port 4789
 vxlan vlan 100 vni 10100
 vxlan vlan 200 vni 10200
!
interface Management1
 vrf MGMT
 ip address 192.168.100.101/24
!
ip routing
ip routing vrf MGMT
ip routing vrf PROD
!
router bgp 65101
 router-id 10.0.0.101
 neighbor SPINE peer group
 neighbor SPINE remote-as 65001
 neighbor 10.1.1.0 peer group SPINE
 neighbor 10.1.2.0 peer group SPINE
 redistribute connected
!
management api http-commands
 no shutdown
 vrf MGMT
  no shutdown
!
management ssh
 vrf MGMT
!
end
"""
