"""A secret field for Plone content types and registry records."""

from zope.i18nmessageid import MessageFactory

_ = MessageFactory("imio.secretfield")

from imio.secretfield.field import SecretField  # noqa: E402
from imio.secretfield.secret import Secret  # noqa: E402

__all__ = ["Secret", "SecretField"]
