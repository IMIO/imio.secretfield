"""The secret field."""

from imio.secretfield.interfaces import ISecretField
from imio.secretfield.secret import Secret
from zope.interface import implementer
from zope.schema import Field
from zope.schema.interfaces import IFromUnicode
from zope.schema.interfaces import WrongType


@implementer(ISecretField, IFromUnicode)
class SecretField(Field):
    """A field that holds a Secret, or None when no secret is stored."""

    _type = Secret

    # The registry stores a copy of the field. A stored copy does not have
    # an option that the class got after the copy was made.
    hint_length = 0
    rest_api = False

    def __init__(self, hint_length=0, rest_api=False, **kw):
        if kw.get("default") is not None:
            raise ValueError("A secret field has no default value.")
        if hint_length < 0:
            raise ValueError("The hint length cannot be negative.")
        self.hint_length = hint_length
        self.rest_api = rest_api
        super().__init__(**kw)

    def _validate(self, value):
        # The error of the stock check holds the value. A plain text that
        # code gives in place of a Secret must not go to an error or a log.
        if not isinstance(value, Secret):
            error = WrongType(type(value), Secret, self.__name__)
            raise error.with_field_and_value(self, None)
        super()._validate(value)

    def fromUnicode(self, value):
        """Return the Secret for a plain text. An empty text gives no secret."""
        secret = Secret(value) if value else self.missing_value
        self.validate(secret)
        return secret
