# -*- coding: utf-8 -*-
# ==============================================================================
# MIT License
#
# Copyright (c) 2026 Albert Moky
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
# ==============================================================================

from typing import Optional

from dimples import DateTime
from dimples import EntityType
from dimples import ID
from dimples import Envelope, Content
from dimples import Facebook
from dimples import DocumentUtils

from dimples.utils import Log
from dimples.client import Checkpoint


"""
    Filter for group message
"""


async def check_group(content: Content, envelope: Envelope, facebook: Facebook) -> bool:
    if content.group is None:
        # not group message
        return envelope.group is None and envelope.receiver.is_user
    # check group member
    cp = Checkpoint()
    return await cp.check_group(content=content, envelope=envelope, facebook=facebook)


async def filter_text(text: str, content: Content, envelope: Envelope, facebook: Facebook) -> Optional[str]:
    sender = envelope.sender
    receiver = envelope.receiver
    #
    #  ignore bot message
    #
    if EntityType.BOT == sender.type:
        if len(text) > 128:
            text = '%s ... %s' % (text[:100], text[-22:])
        Log.info('ignore message from another bot: %s, "%s"' % (sender, text))
        return None
    elif EntityType.STATION == sender.type:
        if len(text) > 128:
            text = '%s ... %s' % (text[:100], text[-22:])
        Log.info('ignore message from station: %s, "%s"' % (sender, text))
        return None
    #
    #  ignore timeout message
    #
    req_time = content.time
    assert req_time is not None, 'request error: %s' % envelope
    dt = DateTime.now() - req_time
    if dt > 600:
        # Old message, ignore it
        Log.warning(msg='ignore expired message from %s: %s' % (sender, req_time))
        return None
    #
    #  only filter for group message
    #
    if content.group is None:
        # personal message
        return text
    #
    #   checking for group message
    #
    bot_name = await _get_nickname(identifier=receiver, facebook=facebook)
    if bot_name is not None and len(bot_name) > 0:
        # checking '@nickname '
        at = '@%s ' % bot_name
        naked = text.replace(at, '')
        at = '@%s' % bot_name
        if text.endswith(at):
            naked = naked[:-len(at)]
        if naked != text:
            return naked
    else:
        assert False, 'receiver error: %s' % receiver
    # not for me
    if len(text) > 128:
        text = '%s ... %s' % (text[:100], text[-22:])
    Log.info('ignore group message that not querying me("%s" %s): "%s"' % (bot_name, receiver, text))


async def _get_nickname(identifier: ID, facebook: Facebook) -> Optional[str]:
    docs = await facebook.get_documents(identifier=identifier)
    visa = DocumentUtils.last_visa(documents=docs)
    if visa is not None:
        return visa.name
    last = DocumentUtils.last_document(documents=docs)
    if last is not None:
        return DocumentUtils.get_document_name(document=last)
