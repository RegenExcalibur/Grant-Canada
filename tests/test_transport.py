# SPDX-License-Identifier: Apache-2.0
import unittest
from civitas.transport import classify
class TransportTests(unittest.TestCase):
    def test_dns(self):self.assertEqual(classify(6,{}),"DNS_RESOLUTION_FAILED")
    def test_connection(self):self.assertEqual(classify(7,{}),"CONNECTION_FAILED")
    def test_tls(self):self.assertEqual(classify(60,{}),"TLS_FAILED")
    def test_timeout_stages(self):
        for m,want in (({},"PRE_CONNECTION_TIMEOUT"),({"time_connect":1},"PRE_TLS_COMPLETION_TIMEOUT"),({"time_connect":1,"time_appconnect":2},"RESPONSE_START_TIMEOUT"),({"time_connect":1,"time_appconnect":2,"time_starttransfer":3},"TRANSFER_TIMEOUT")):
            self.assertEqual(classify(28,m),want)
    def test_http(self):self.assertEqual(classify(0,{"http_code":302}),"HTTP_NOT_200")
    def test_success(self):self.assertEqual(classify(0,{"http_code":200}),"RESPONSE_RECEIVED")
    def test_size(self):self.assertEqual(classify(63,{}),"BYTE_LIMIT")
