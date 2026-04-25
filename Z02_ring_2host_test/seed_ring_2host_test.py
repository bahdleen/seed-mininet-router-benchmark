#!/usr/bin/env python3
# encoding: utf-8

from seedemu.layers import Base, Routing, Ospf
from seedemu.compiler import Docker, Platform
from seedemu.core import Emulator


def run():
    emu = Emulator()
    base = Base()
    routing = Routing()
    ospf = Ospf()

    ring = base.createAutonomousSystem(100)

    # ring links
    ring.createNetwork('net12', '10.0.12.0/24')
    ring.createNetwork('net23', '10.0.23.0/24')
    ring.createNetwork('net34', '10.0.34.0/24')
    ring.createNetwork('net45', '10.0.45.0/24')
    ring.createNetwork('net56', '10.0.56.0/24')
    ring.createNetwork('net61', '10.0.61.0/24')

    # host LANs for first test only
    ring.createNetwork('lan1', '10.1.0.0/24')
    ring.createNetwork('lan2', '10.2.0.0/24')

    r1 = ring.createRouter('r1')
    r2 = ring.createRouter('r2')
    r3 = ring.createRouter('r3')
    r4 = ring.createRouter('r4')
    r5 = ring.createRouter('r5')
    r6 = ring.createRouter('r6')

    for r in [r1, r2, r3, r4, r5, r6]:
        r.addSoftware('iperf3')
        r.addSoftware('iputils-ping')
        r.addSoftware('traceroute')
        r.addSoftware('net-tools')
        r.addSoftware('tcpdump')
        r.addSoftware('mtr-tiny')

    # keep ring exactly like the working script
    r1.joinNetwork('net12').joinNetwork('net61').joinNetwork('lan1', address='10.1.0.254')
    r2.joinNetwork('net12').joinNetwork('net23').joinNetwork('lan2', address='10.2.0.254')
    r3.joinNetwork('net23').joinNetwork('net34')
    r4.joinNetwork('net34').joinNetwork('net45')
    r5.joinNetwork('net45').joinNetwork('net56')
    r6.joinNetwork('net56').joinNetwork('net61')

    # two hosts only for first validation
    h1 = ring.createHost('h1')
    h1.joinNetwork('lan1', address='10.1.0.10')
    h1.addSoftware('iperf3')
    h1.addSoftware('iputils-ping')
    h1.addSoftware('traceroute')
    h1.addSoftware('net-tools')
    h1.addSoftware('tcpdump')
    h1.addSoftware('mtr-tiny')
    h1.appendStartCommand('ip route replace default via 10.1.0.254')

    h2 = ring.createHost('h2')
    h2.joinNetwork('lan2', address='10.2.0.10')
    h2.addSoftware('iperf3')
    h2.addSoftware('iputils-ping')
    h2.addSoftware('traceroute')
    h2.addSoftware('net-tools')
    h2.addSoftware('tcpdump')
    h2.addSoftware('mtr-tiny')
    h2.appendStartCommand('ip route replace default via 10.2.0.254')

    emu.addLayer(base)
    emu.addLayer(routing)
    emu.addLayer(ospf)

    emu.render()

    docker = Docker(platform=Platform.AMD64)
    emu.compile(docker, './output', override=True)

    print('Built 6-router ring with 2 hosts into ./output')
    print('h1 = 10.1.0.10')
    print('h2 = 10.2.0.10')


if __name__ == "__main__":
    run()
