# -*- coding: utf-8 -*-

# Copyright: (c) 2021, Orion Poplawski <orion@nwra.com>
# Copyright: (c) 2019, Frederic Bor <frederic.bor@wanadoo.fr>
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type
import base64
import re
from ansible_collections.pfsensible.core.plugins.module_utils.module_base import PFSenseModuleBase

# The defaults of the web GUI, for the options omitted when the module creates the configuration
ZABBIX_AGENT_CREATE_DEFAULTS = dict(
    serveractive='',
    listenip='0.0.0.0',
    listenport=10050,
    refreshactchecks=120,
    timeout=3,
    buffersend=5,
    buffersize=100,
    startagents=3,
    tlsconnect='unencrypted',
    tlsaccept=['unencrypted'],
    tlscafile='none',
    tlscaso=False,
    tlscrlfile='none',
    tlscertfile='none',
    tlspskidentity='',
    tlspskfile='',
    userparams='',
    enabled=False,
)

ZABBIX_AGENT_ARGUMENT_SPEC = dict(
    hostname=dict(required=True, type='str'),
    server=dict(required=True, type='str'),
    serveractive=dict(type='str'),
    listenip=dict(type='str'),
    listenport=dict(type='int'),
    refreshactchecks=dict(type='int'),
    timeout=dict(type='int'),
    buffersend=dict(type='int'),
    buffersize=dict(type='int'),
    startagents=dict(type='int'),
    tlsconnect=dict(choices=['unencrypted', 'psk', 'cert']),
    tlsaccept=dict(type='list', choices=['unencrypted', 'psk', 'cert'], elements='str'),
    tlscafile=dict(type='str'),
    tlscaso=dict(type='bool'),
    tlscrlfile=dict(type='str'),
    tlscertfile=dict(type='str'),
    tlspskidentity=dict(type='str'),
    tlspskfile=dict(type='str'),
    userparams=dict(type='str'),
    enabled=dict(type='bool'),
)

# What Ansible shows in place of a no_log value
REDACTED = 'VALUE_SPECIFIED_IN_NO_LOG_PARAMETER'


class PFSenseZabbixAgentModule(PFSenseModuleBase):
    """ module managing pfsense zabbix-agent configuration """

    @staticmethod
    def get_argument_spec():
        """ return argument spec """
        return ZABBIX_AGENT_ARGUMENT_SPEC

    ##############################
    # init
    #
    def __init__(self, module, pfsense=None):
        super(PFSenseZabbixAgentModule, self).__init__(module, pfsense)
        self.name = "pfsense_zabbix_agent"
        self.obj = dict()

        # pkgs_elt = self.pfsense.get_element('installedpackages')
        # if pkgs_elt is None:
        # The zabbixagentlts element is not created on package install
        self.root_elt = self.pfsense.get_element('installedpackages')
        if self.root_elt is None:
            self.module.fail_json(msg='Unable to find installed packages configuration entry. Are you sure zabbix-agent is installed?')
        # zabbixagent_elt = pkgs_elt.find('zabbixagentlts')
        # if zabbixagent_elt is None:
        #     zabbixagent_elt = self.pfsense.new_element('zabbixagentlts')
        #     pkgs_elt.append(zabbixagent_elt)
        # self.root_elt = zabbixagent_elt.find('config')
        # if self.root_elt is None:
        #     self.root_elt = self.pfsense.new_element('config')
        #     zabbixagent_elt.append(self.root_elt)

    ##############################
    # params processing
    #
    def _params_to_obj(self):
        """ return a dict from module params """
        self.target_elt = self._find_target()
        config_elt = self.target_elt.find('config') if self.target_elt is not None else None
        if config_elt is None:
            # A new configuration gets the defaults of the web GUI
            obj = dict()
            for key, value in ZABBIX_AGENT_CREATE_DEFAULTS.items():
                if self.params[key] is None:
                    self.params[key] = value
        else:
            # Omitted options keep their stored value
            obj = self.pfsense.element_to_dict(config_elt)

        for key in self.params.keys():
            if self.params[key] is None:
                continue
            if key == 'enabled':
                self._get_ansible_param_bool(obj, key, fname='agentenabled', value='on', force=True)
            elif key == 'tlsaccept':
                obj[key] = ','.join(self.params[key])
            elif key == 'tlscaso':
                self._get_ansible_param_bool(obj, key, value='on', force=True)
            elif key == 'userparams':
                # Store the text as the web GUI does: trimmed, with the CRLF line ends a browser sends for a textarea
                userparams = re.sub(r'\r\n|\r|\n', '\r\n', self.params[key]).strip(' \t\n\r\0\x0b')
                obj['userparams'] = base64.b64encode(userparams.encode()).decode()
            else:
                self._get_ansible_param(obj, key)

        return dict(config=obj)

    def _validate_params(self):
        """ do some extra checks on input parameters """
        for key in ['tlscafile', 'tlscertfile', 'tlscrlfile']:
            if self.params[key] not in (None, 'none'):
                elt = re.sub(r'tls(.*)file', r'\1', key)
                refid = self.pfsense.get_refid(elt, self.params[key])
                if refid is None:
                    self.module.fail_json(msg='Could not find {0} named "{1}".'.format(key, self.params[key]))
                else:
                    self.params[key] = refid

    ##############################
    # XML processing
    #
    def _copy_and_add_target(self):
        """ create the XML target_elt """
        self.pfsense.copy_dict_to_element(self.obj, self.target_elt)
        self.diff['after'] = self.obj.copy()
        self.root_elt.append(self.target_elt)

    def _copy_and_update_target(self):
        """ update the XML target_elt """
        before = self.pfsense.element_to_dict(self.target_elt)
        self.diff['before'] = before.copy()
        changed = self.pfsense.copy_dict_to_element(self.obj, self.target_elt)
        self.diff['after'] = self.pfsense.element_to_dict(self.target_elt)
        if self._remove_deleted_params():
            changed = True

        return (before, changed)

    def _create_target(self):
        """ create the XML target_elt """
        zabbix_elt = self.pfsense.new_element('zabbixagentlts')
        zabbix_elt.append(self.pfsense.new_element('config'))

        return zabbix_elt

    def _find_target(self):
        """ find the XML target_elt """
        result = self.root_elt.findall("./zabbixagentlts")
        if len(result) == 1:
            return result[0]
        elif len(result) > 1:
            self.module.fail_json(msg='Found multiple zabbix-agent configs.')
        else:
            return None

    ##############################
    # run
    #
    def run(self, params):
        """ process input params to add/update/delete """
        self.params = params
        self.target_elt = None
        self._check_deprecated_params()
        self._check_onward_params()
        self._validate_params()

        self.obj = self._params_to_obj()
        if self.target_elt is None:
            self.target_elt = self._find_target()

        self._add()
        self._hide_psk()

    def _hide_psk(self):
        """ hide the pre-shared key in the diff: the stored key may differ from the one Ansible masks """
        for key, snapshot in self.diff.items():
            config = snapshot.get('config')
            if isinstance(config, dict) and config.get('tlspskfile'):
                self.diff[key] = dict(snapshot, config=dict(config, tlspskfile=REDACTED))

    def _update(self):
        """ make the target pfsense reload zabbix-agent """
        return self.pfsense.phpshell('''require_once("zabbix-agent.inc");
sync_package_zabbix_agent();''')

    ##############################
    # Logging
    #
    def _log_fields(self, before=None):
        """ generate pseudo-CLI command fields parameters to create an obj """
        values = ''
        if before is None:
            values += self.format_cli_field(self.params, 'hostname')
        else:
            values += self.format_updated_cli_field(self.obj, before, 'hostname', add_comma=(values))
        return values

    def _get_obj_name(self):
        """ return obj's name """
        return "'zabbixagent'"
