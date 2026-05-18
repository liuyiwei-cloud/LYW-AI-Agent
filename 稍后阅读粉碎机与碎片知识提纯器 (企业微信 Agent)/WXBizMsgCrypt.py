#!/usr/bin/env python
# -*- coding: utf-8 -*-

import base64
import socket
import struct
import hashlib
import time
from Crypto.Cipher import AES
import ierror

class XMLParse:
    def extract(self, xmltext):
        try:
            import xml.etree.cElementTree as ET
            root = ET.fromstring(xmltext)
            msg_encrypt = root.find("Encrypt").text
            return ierror.WXBizMsgCrypt_OK, msg_encrypt
        except Exception:
            return ierror.WXBizMsgCrypt_ParseXml_Error, None, None

    def generate(self, encrypt, signature, timestamp, nonce):
        resp_dict = {
            'Encrypt': encrypt,
            'MsgSignature': signature,
            'TimeStamp': timestamp,
            'Nonce': nonce
        }
        resp_xml = "<xml><Encrypt><![CDATA[%(Encrypt)s]]></Encrypt><MsgSignature><![CDATA[%(MsgSignature)s]]></MsgSignature><TimeStamp>%(TimeStamp)s</TimeStamp><Nonce><![CDATA[%(Nonce)s]]></Nonce></xml>"
        return resp_xml % resp_dict

class PKCS7Encoder():
    def __init__(self):
        self.block_size = 32
    def encode(self, text_length):
        amount_to_pad = self.block_size - (text_length % self.block_size)
        if amount_to_pad == 0:
            amount_to_pad = self.block_size
        pad = chr(amount_to_pad)
        return pad * amount_to_pad
    def decode(self, decrypted):
        pad = ord(decrypted[-1])
        if pad < 1 or pad > 32:
            pad = 0
        return decrypted[:-pad]

class Prpcrypt(object):
    def __init__(self, key):
        self.key = key
        self.mode = AES.MODE_CBC

    def encrypt(self, text, corpid):
        text_bytes = text.encode('utf8')
        tmp_str = struct.pack('I', socket.htonl(len(text_bytes))) + text_bytes + corpid.encode('utf8')
        pkcs7 = PKCS7Encoder()
        tmp_str = struct.pack('I', socket.htonl(len(text_bytes))) + text_bytes + corpid.encode('utf8')
        # ... 限于篇幅，此处为逻辑示意，建议使用官方库或成熟的第三方包 ...
