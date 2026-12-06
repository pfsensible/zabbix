# Copyright: (c) 2026, Romain Tiennot
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type

import base64
import os
import xml.etree.ElementTree as ET
from unittest.mock import patch

from ansible_collections.community.internal_test_tools.tests.unit.plugins.modules.utils import set_module_args
from ansible_collections.pfsensible.zabbix.plugins.modules import pfsense_zabbix_agent
from ansible_collections.pfsensible.core.plugins.module_utils.pfsense import PFSenseModule
from ansible_collections.pfsensible.core.tests.unit.plugins.modules.pfsense_module import TestPFSenseModule


parse_xml = ET.parse


def b64(text):
    return base64.b64encode(text.encode()).decode()


# User parameters as the web GUI stores them: the lines of its textarea, with the CRLF line ends of the browser
USERPARAMS = 'UserParameter=pf.states,pfctl -si | grep current\r\nUserParameter=pf.mbufs,netstat -m | head -1'
# A configuration saved by the web GUI
SETTINGS = dict(
    agentenabled='on', server='192.0.2.10', serveractive='', hostname='fw1', listenip='192.0.2.1', listenport='10050',
    refreshactchecks='120', timeout='10', buffersend='5', buffersize='100', startagents='3', tlsconnect='unencrypted',
    tlsaccept='unencrypted', tlscafile='none', tlscaso='', tlscrlfile='none', tlscertfile='none', tlspskidentity='',
    tlspskfile='', userparams=b64(USERPARAMS),
)
SYNC = 'sync_package_zabbix_agent();'


class TestPFSenseZabbixAgentModule(TestPFSenseModule):
    module = pfsense_zabbix_agent

    def setUp(self):
        super(TestPFSenseZabbixAgentModule, self).setUp()
        if hasattr(self, "mock_parse"):
            # Core 0.7.2 mocks the XML parser. Route reads and writes to the test config.
            os.close(self.mkstemp.return_value[0])
            self.parse.side_effect = lambda path: parse_xml(self.tmp_file)
            write_config = patch.object(PFSenseModule, "write_config", autospec=True, side_effect=self.save_config)
            write_config.start()
            self.addCleanup(write_config.stop)
        self.write_config(SETTINGS)

    def save_config(self, helper, *args, **kwargs):
        helper.tree.write(self.tmp_file, encoding="utf-8", short_empty_elements=False)

    def run_module(self, changed=False, **params):
        with set_module_args(dict(hostname='fw1', server='192.0.2.10', **params)):
            return self.changed(changed)

    def write_config(self, settings=None):
        package = ''
        if settings is not None:
            package = '<zabbixagentlts><config>{0}</config></zabbixagentlts>'.format(
                ''.join('<{0}>{1}</{0}>'.format(key, value) for key, value in settings.items()))
        with open(self.tmp_file, 'w') as config:
            config.write('<pfsense><version>24.0</version><installedpackages>{0}</installedpackages></pfsense>'.format(package))

    def settings(self):
        return {elt.tag: elt.text or '' for elt in ET.parse(self.tmp_file).find('installedpackages/zabbixagentlts/config')}

    def test_omitted_options_keep_their_value(self):
        self.run_module()
        self.assertEqual(self.settings(), SETTINGS)
        self.phpshell.assert_not_called()

    def test_change_keeps_other_options(self):
        self.run_module(changed=True, timeout=3)
        self.assertEqual(self.settings(), dict(SETTINGS, timeout='3'))
        self.assertIn(SYNC, self.phpshell.call_args[0][0])
        self.run_module(timeout=3)

    def test_disable(self):
        self.run_module(changed=True, enabled=False)
        self.assertEqual(self.settings(), dict(SETTINGS, agentenabled=''))
        self.run_module(enabled=False)

    def test_create_with_defaults(self):
        self.write_config()
        self.run_module(changed=True)
        self.assertEqual(self.settings(), dict(
            agentenabled='', server='192.0.2.10', serveractive='', hostname='fw1', listenip='0.0.0.0', listenport='10050',
            refreshactchecks='120', timeout='3', buffersend='5', buffersize='100', startagents='3', tlsconnect='unencrypted',
            tlsaccept='unencrypted', tlscafile='none', tlscaso='', tlscrlfile='none', tlscertfile='none', tlspskidentity='',
            tlspskfile='', userparams='',
        ))
        self.assertIn(SYNC, self.phpshell.call_args[0][0])
        self.run_module()

    def test_create_with_options(self):
        self.write_config()
        self.run_module(changed=True, enabled=True, listenport=10051, tlsaccept=['unencrypted', 'psk'])
        settings = self.settings()
        self.assertEqual((settings['agentenabled'], settings['listenport'], settings['tlsaccept']), ('on', '10051', 'unencrypted,psk'))
        self.assertEqual((settings['listenip'], settings['timeout']), ('0.0.0.0', '3'))
        self.run_module(enabled=True, listenport=10051, tlsaccept=['unencrypted', 'psk'])

    def test_userparams_of_the_web_gui(self):
        # The lines of a YAML block: LF line ends, and one after the last line
        self.run_module(userparams=USERPARAMS.replace('\r\n', '\n') + '\n')
        self.assertEqual(self.settings()['userparams'], b64(USERPARAMS))

    def test_userparams_line_ends(self):
        self.run_module(changed=True, userparams='  UserParameter=a,echo a\nUserParameter=b,echo b\rUserParameter=c,echo c\r\n\n')
        self.assertEqual(self.settings()['userparams'], b64('UserParameter=a,echo a\r\nUserParameter=b,echo b\r\nUserParameter=c,echo c'))
        self.run_module(userparams='UserParameter=a,echo a\r\nUserParameter=b,echo b\r\nUserParameter=c,echo c')

    def test_check_mode(self):
        self.run_module(changed=True, timeout=3, _ansible_check_mode=True)
        self.assertEqual(self.settings(), SETTINGS)
        self.phpshell.assert_not_called()

    def test_unknown_ca(self):
        with set_module_args(dict(hostname='fw1', server='192.0.2.10', tlscafile='Zabbix CA')):
            self.assertEqual(self.failed()['msg'], 'Could not find tlscafile named "Zabbix CA".')
