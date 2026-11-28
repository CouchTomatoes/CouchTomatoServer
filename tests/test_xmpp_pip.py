"""XMPP notifications use the pip `xmpppy` package (the vendored libs/xmpp copy was removed).

The full path was proved by hand against a real Prosody server (PR body); this pins the import
and the calls the notifier makes into the library.
"""
import inspect
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'libs'))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import xmpp

from couchpotato.core.notifications import xmpp_
from couchpotato.core.notifications.xmpp_ import Xmpp


CONF = {'username': 'sender@example.org/bot', 'password': 'pw', 'hostname': 'chat.example.org',
        'port': 5222, 'to': 'me@example.org'}


class XmppPipTest(unittest.TestCase):

    def notifier(self):
        n = Xmpp.__new__(Xmpp)
        n.conf = lambda key, *a, **kw: CONF.get(key)
        return n

    def test_pip_xmpppy_is_used(self):
        self.assertNotIn(os.sep + 'libs' + os.sep, xmpp.__file__)
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'libs', 'xmpp')))

    def test_jid_parts_come_from_the_library(self):
        jid = xmpp.protocol.JID(CONF['username'])
        self.assertEqual((jid.getNode(), jid.getDomain(), jid.getResource()), ('sender', 'example.org', 'bot'))

    def test_library_signatures_match_the_calls(self):
        # Client.send is plugged in by the dispatcher at connect time, so the mock below can't be
        # autospecced; pin the real signatures the notifier relies on instead.
        self.assertIn('server', inspect.signature(xmpp.Client.connect).parameters)
        self.assertIn('resource', inspect.signature(xmpp.Client.auth).parameters)
        self.assertIn('debug', inspect.signature(xmpp.Client.__init__).parameters)
        inspect.signature(xmpp.protocol.Message).bind(to='a@b', body='x', typ='chat')

    @mock.patch.object(xmpp_, 'sleep')
    @mock.patch.object(xmpp, 'Client')
    def test_sends_a_chat_message(self, client_cls, _sleep):
        client = client_cls.return_value
        client.connect.return_value = 'tcp'
        client.auth.return_value = 'sasl'

        self.assertTrue(self.notifier().notify('Hello'))

        client_cls.assert_called_once_with('example.org', debug=[])
        client.connect.assert_called_once_with(server=('chat.example.org', 5222))
        client.auth.assert_called_once_with('sender', 'pw', resource='bot')
        msg = client.send.call_args[0][0]
        self.assertEqual((str(msg.getTo()), msg.getBody(), msg.getType()), ('me@example.org', 'Hello', 'chat'))

    @mock.patch.object(xmpp_, 'sleep')
    @mock.patch.object(xmpp, 'Client')
    def test_failed_auth_returns_false_and_sends_nothing(self, client_cls, _sleep):
        client = client_cls.return_value
        client.connect.return_value = 'tcp'
        client.auth.return_value = None

        self.assertFalse(self.notifier().notify('Hello'))
        client.send.assert_not_called()


if __name__ == '__main__':
    unittest.main()
