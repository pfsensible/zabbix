===============================
Pfsensible.Zabbix Release Notes
===============================

.. contents:: Topics

v0.1.1
======

Minor Changes
-------------

- pfsense_zabbix_agent - omitted options keep their current value instead of being reset to the module defaults, which now only apply when the module creates the configuration. A task that relied on an omitted option to reset it, for example to disable the agent or remove ``userparams``, must now set it.

Security Fixes
--------------

- pfsense_zabbix_agent - the pre-shared key (``tlspskfile``) is no longer shown in the module arguments or in the diff.

Bugfixes
--------

- pfsense_zabbix_agent - store ``userparams`` as the web GUI does, with CRLF line ends and without the whitespace at its start and end. Lines joined with LF no longer change the user parameters saved in the web GUI. User parameters that an earlier version stored with LF line ends or a final newline are rewritten once by the next run, which reports a change and restarts the agent when it is enabled.

v0.1.0
======

New Modules
-----------

- pfsensible.zabbix.pfsense_zabbix_agent - Manage pfSense zabbix-agent configuration.
