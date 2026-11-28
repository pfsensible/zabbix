#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2021-2022, Orion Poplawski <orion@nwra.com>
# Copyright: (c) 2019, Frederic Bor <frederic.bor@wanadoo.fr>
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = r'''
---
module: pfsense_zabbix_agent
short_description: Manage pfSense zabbix-agent configuration
description:
  - Manage pfSense zabbix-agent configuration.
  - Omitted options preserve existing settings. When the module creates the configuration, they get the defaults of the web GUI.
version_added: "0.1.0"
author: "Orion Poplawski (@opoplawski)"
options:
  hostname:
    description: The hostname of the agent.
    required: true
    type: str
  server:
    description: The hostname or IP address of the zabbix server.
    required: true
    type: str
  serveractive:
    description: The hostname or IP address of the zabbix server for active checks.
    required: false
    type: str
  listenip:
    description: The IP address for the agent to listen on. V(0.0.0.0) for a new configuration.
    required: false
    type: str
  listenport:
    description: The port for the agent to listen on. V(10050) for a new configuration.
    required: false
    type: int
  refreshactchecks:
    description: The agent will refresh list of active checks once per this number of seconds. V(120) for a new configuration.
    required: false
    type: int
  timeout:
    description: Do not spend more than this many seconds on getting requested value. V(3) for a new configuration.
    required: false
    type: int
  buffersend:
    description: Do not keep data longer than this many seconds in buffer. V(5) for a new configuration.
    required: false
    type: int
  buffersize:
    description:
      - Maximum number of values in the memory buffer. The agent will send all collected data to Zabbix server or proxy if the buffer is full.
      - V(100) for a new configuration.
    required: false
    type: int
  startagents:
    description: Number of pre-forked instances of zabbix_agentd that process passive checks. V(3) for a new configuration.
    required: false
    type: int
  tlsconnect:
    description: How the agent should connect to server or proxy. Used for active checks. V(unencrypted) for a new configuration.
    required: false
    choices: ['unencrypted', 'psk', 'cert']
    type: str
  tlsaccept:
    description: What incoming connections to accept. V(unencrypted) for a new configuration.
    required: false
    choices: ['unencrypted', 'psk', 'cert']
    type: list
    elements: str
  tlscafile:
    description: Top-level CA certificate for peer certificate verification. V(none) for a new configuration.
    required: false
    type: str
  tlscaso:
    description: Use the CA certificate list from the operating system. V(false) for a new configuration.
    required: false
    type: bool
  tlscrlfile:
    description: Certificate revocation list. V(none) for a new configuration.
    required: false
    type: str
  tlscertfile:
    description: Agent certificate. V(none) for a new configuration.
    required: false
    type: str
  tlspskidentity:
    description: Unique, case sensitive string used to identify the pre-shared key.
    required: false
    type: str
  tlspskfile:
    description: Pre-shared key. It is not shown in the output, nor in the diff.
    required: false
    type: str
  userparams:
    description:
      - User parameters, one per line.
      - As the web GUI does, the text is stored with CRLF line ends and without the whitespace at its start and end.
    required: false
    type: str
  enabled:
    description: Enable or disable zabbix-agent. V(false) for a new configuration.
    type: bool
notes:
requirements:
  - pfsensible.core >= 0.4.0
'''

EXAMPLES = r'''
- name: Configure Zabbix agent
  pfsense_zabbix_agent:
    enabled: yes
    hostname: "{{ ansible_nodename }}"
    server: "{{ zabbix_server }}"
    serveractive: "{{ zabbix_server }}"
    listenip: "{{ ansible_igb0.ipv4[0].address if ansible_igb0 is defined else ansible_ix0.ipv4[0].address }}"
  become: yes
'''

RETURN = r'''
commands:
    description: the set of commands that would be pushed to the remote device (if pfSense had a CLI)
    returned: always
    type: list
    sample: ["create zabbix_agent 'hostname=myfirewall'"]
'''

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.pfsensible.zabbix.plugins.module_utils.zabbix_agent import PFSenseZabbixAgentModule, ZABBIX_AGENT_ARGUMENT_SPEC


def main():
    module = AnsibleModule(
        argument_spec=ZABBIX_AGENT_ARGUMENT_SPEC,
        supports_check_mode=True)

    pfmodule = PFSenseZabbixAgentModule(module)
    pfmodule.run(module.params)
    pfmodule.commit_changes()


if __name__ == '__main__':
    main()
