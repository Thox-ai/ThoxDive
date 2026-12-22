# SPDX-License-Identifier: MIT
"""The device link this build trusts.

Ask THOXY reaches a workstation over one point-to-point link, normally the device's own
USB network. Which addresses make up that link is the device image's to say, so this
source names none: it pairs on loopback only, which is how its tests and the recorded
walkthrough ran. A device build replaces this file with its own two values.

DEVICE        the device's own address on the link, or None for loopback only
WORKSTATIONS  the addresses a paired workstation may hold on that link
"""

DEVICE = None
WORKSTATIONS = frozenset()
