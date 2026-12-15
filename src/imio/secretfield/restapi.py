"""The secret field in the REST API.

A secret field with rest_api is a normal field. A response gives the plain
text of its Secret and a request can set it. plone.restapi applies the
permissions of the field.

The REST API does not know a secret field without rest_api. The representation
of a content item does not hold the field, and a request cannot change it. A
client can thus send a representation back and the secret stays.

A control panel cannot leave a field out. It gives JSON null for a field
without rest_api and refuses a request that names it.

The registry endpoints get a value without its field. They give JSON null for
each Secret.
"""

from imio.secretfield.interfaces import ISecretField
from imio.secretfield.secret import Secret
from plone.dexterity.interfaces import IDexterityContent
from plone.dexterity.utils import iterSchemata
from plone.registry.interfaces import IRegistry
from plone.rest.interfaces import IAPIRequest
from plone.restapi.deserializer.dxcontent import DeserializeFromJson
from plone.restapi.deserializer.dxfields import DefaultFieldDeserializer
from plone.restapi.interfaces import IDeserializeFromJson
from plone.restapi.interfaces import IFieldDeserializer
from plone.restapi.interfaces import IFieldSerializer
from plone.restapi.interfaces import IJsonCompatible
from plone.restapi.interfaces import ISchemaSerializer
from plone.restapi.interfaces import ISerializeToJson
from plone.restapi.serializer.dxfields import DefaultFieldSerializer
from plone.restapi.serializer.registry import SerializeRegistryToJson
from plone.restapi.serializer.schema import SerializeSchemaToJson
from zope.component import adapter
from zope.interface import implementer
from zope.interface import Interface
from zope.interface.interfaces import IInterface
from zope.publisher.interfaces.browser import IBrowserRequest
from zope.schema import getFields


def hidden_names(schema):
    """Return the names of the secret fields without rest_api of a schema."""
    return [
        name
        for name, field in getFields(schema).items()
        if ISecretField.providedBy(field) and not field.rest_api
    ]


@implementer(IJsonCompatible)
@adapter(Secret)
def secret_to_json(secret):
    """Give JSON null for a Secret."""
    return None


@implementer(IFieldSerializer)
@adapter(ISecretField, IDexterityContent, Interface)
class SecretFieldSerializer(DefaultFieldSerializer):
    """Give the plain text for a field with rest_api, else JSON null.

    A stored value that is not a Secret gives JSON null. This hides a plain
    text that an adopter did not convert to a Secret.
    """

    def __call__(self):
        value = self.get_value()
        if self.field.rest_api and isinstance(value, Secret):
            return value.reveal()
        return None


@implementer(IFieldDeserializer)
@adapter(ISecretField, IDexterityContent, IBrowserRequest)
class SecretFieldDeserializer(DefaultFieldDeserializer):
    """Refuse each value for a field without rest_api.

    A request on a content item does not come here for such a field. A request
    on a control panel does.
    """

    def __call__(self, value):
        if not self.field.rest_api:
            raise ValueError("The REST API cannot set this field.")
        return super().__call__(value)


@implementer(ISchemaSerializer)
@adapter(IInterface, IDexterityContent, Interface)
class SecretSchemaSerializer(SerializeSchemaToJson):
    """Leave the secret fields without rest_api out of a content item."""

    def __call__(self):
        result = super().__call__()
        for name in hidden_names(self.schema):
            result.pop(name, None)
        return result


@implementer(IDeserializeFromJson)
@adapter(IDexterityContent, IAPIRequest)
class SecretContentDeserializer(DeserializeFromJson):
    """Ignore the secret fields without rest_api in a request on a content item."""

    def get_schema_data(self, data, validate_all, create=False):
        hidden = set()
        for schema in iterSchemata(self.context):
            hidden.update(hidden_names(schema))
        data = {name: value for name, value in data.items() if name not in hidden}
        return super().get_schema_data(data, validate_all, create)


@implementer(ISerializeToJson)
@adapter(IRegistry, IAPIRequest)
class SecretRegistrySerializer(SerializeRegistryToJson):
    """Give the listing of the registry, with JSON null for each Secret.

    The serializer of plone.restapi puts each value in the listing as it is.
    """

    def __call__(self):
        results = super().__call__()
        for item in results["items"]:
            if isinstance(item["value"], Secret):
                item["value"] = None
        return results
