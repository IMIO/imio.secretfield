"""GenericSetup export and import of the secret records of the registry."""

from imio.secretfield.interfaces import ISecretField
from imio.secretfield.registry import PersistentSecretField
from plone.app.registry.exportimport.fields import PersistentFieldHandler
from plone.supermodel.interfaces import IToUnicode
from zope.component import adapter
from zope.interface import implementer


@implementer(IToUnicode)
@adapter(ISecretField)
class SecretToUnicode:
    """Write a blank value for a Secret.

    An export holds no plain text and no mask. An import of the mask would
    store the mask as a Secret.
    """

    def __init__(self, context):
        self.context = context

    def toUnicode(self, value):
        return ""


PersistentSecretFieldHandler = PersistentFieldHandler(PersistentSecretField)
