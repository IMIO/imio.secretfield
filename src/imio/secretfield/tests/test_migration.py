"""Tests of the helpers that turn stored plain texts into Secrets."""

from Acquisition import aq_base
from imio.secretfield import Secret
from imio.secretfield import SecretField
from imio.secretfield.migration import convert_attribute
from imio.secretfield.migration import convert_registry_records
from imio.secretfield.registry import PersistentSecretField
from imio.secretfield.testing import IMIO_SECRETFIELD_INTEGRATION_TESTING
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.dexterity.utils import createContentInContainer
from plone.registry import field
from plone.registry import Record
from plone.registry.interfaces import IRegistry
from zope import schema
from zope.component import getUtility
from zope.interface import Interface

import unittest


class IServiceSettings(Interface):
    """Schema of registry records. The registry holds them as text records."""

    url = schema.TextLine(title="URL", required=False)
    password = SecretField(title="Password", required=False)
    api_key = SecretField(title="API key", required=False, hint_length=4)
    token = SecretField(title="Token", required=True)


PREFIX = IServiceSettings.__identifier__


class TestMigration(unittest.TestCase):

    layer = IMIO_SECRETFIELD_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.registry = getUtility(IRegistry)
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.doc = createContentInContainer(self.portal, "SecretDoc", id="doc")

    def add_text_record(self, name, value, prefix=PREFIX):
        """Add the text record of a field of the schema."""
        text_field = field.TextLine(title=IServiceSettings[name].title, required=False)
        text_field.interfaceName = IServiceSettings.__identifier__
        text_field.fieldName = name
        self.registry.records[f"{prefix}.{name}"] = Record(text_field, value)

    def test_convert_attribute_turns_a_plain_text_into_a_secret(self):
        self.doc.password = "s3cr3t"

        self.assertTrue(convert_attribute(self.doc, "password"))

        self.assertEqual(self.doc.password, Secret("s3cr3t"))

    def test_convert_attribute_turns_an_empty_text_into_no_secret(self):
        self.doc.password = ""

        self.assertTrue(convert_attribute(self.doc, "password"))

        self.assertIsNone(self.doc.password)

    def test_convert_attribute_changes_nothing_the_second_time(self):
        self.doc.password = "s3cr3t"
        convert_attribute(self.doc, "password")

        self.assertFalse(convert_attribute(self.doc, "password"))
        self.assertFalse(convert_attribute(self.doc, "api_key"))

        self.assertEqual(self.doc.password, Secret("s3cr3t"))
        self.assertIsNone(self.doc.api_key)

    def test_convert_attribute_does_not_take_the_text_of_a_parent(self):
        self.portal.service_key = "s3cr3t"

        self.assertFalse(convert_attribute(self.doc, "service_key"))

        self.assertNotIn("service_key", vars(aq_base(self.doc)))
        self.assertEqual(self.portal.service_key, "s3cr3t")

    def test_convert_registry_records_turns_a_plain_text_into_a_secret(self):
        self.add_text_record("password", "s3cr3t")
        self.add_text_record("api_key", "k3y-value")
        self.add_text_record("token", "")

        changed = convert_registry_records(IServiceSettings)

        self.assertEqual(
            changed, [f"{PREFIX}.password", f"{PREFIX}.api_key", f"{PREFIX}.token"]
        )
        self.assertEqual(self.registry[f"{PREFIX}.password"], Secret("s3cr3t"))
        self.assertEqual(self.registry[f"{PREFIX}.api_key"], Secret("k3y-value"))
        self.assertIsNone(self.registry[f"{PREFIX}.token"])
        record = self.registry.records[f"{PREFIX}.api_key"]
        self.assertIsInstance(record.field, PersistentSecretField)
        self.assertEqual(record.field.hint_length, 4)
        self.assertEqual(record.interfaceName, IServiceSettings.__identifier__)
        self.assertEqual(record.fieldName, "api_key")

    def test_registry_keeps_a_converted_secret_when_it_registers_the_interface(self):
        self.add_text_record("url", "https://service.example.org")
        self.add_text_record("password", "s3cr3t")
        convert_registry_records(IServiceSettings)

        self.registry.registerInterface(IServiceSettings)

        settings = self.registry.forInterface(IServiceSettings)
        self.assertEqual(settings.password, Secret("s3cr3t"))
        self.assertEqual(settings.url, "https://service.example.org")

    def test_convert_registry_records_does_not_change_the_other_records(self):
        self.add_text_record("url", "https://service.example.org")
        url_field = self.registry.records[f"{PREFIX}.url"].field

        changed = convert_registry_records(IServiceSettings)

        self.assertNotIn(f"{PREFIX}.url", changed)
        record = self.registry.records[f"{PREFIX}.url"]
        self.assertIs(record.field, url_field)
        self.assertEqual(record.value, "https://service.example.org")

    def test_convert_registry_records_creates_a_missing_record(self):
        convert_registry_records(IServiceSettings)

        record = self.registry.records[f"{PREFIX}.password"]
        self.assertIsInstance(record.field, PersistentSecretField)
        self.assertIsNone(record.value)

    def test_convert_registry_records_changes_nothing_the_second_time(self):
        self.add_text_record("password", "s3cr3t")
        convert_registry_records(IServiceSettings)

        self.assertEqual(convert_registry_records(IServiceSettings), [])

        self.assertEqual(self.registry[f"{PREFIX}.password"], Secret("s3cr3t"))

    def test_convert_registry_records_uses_the_prefix(self):
        self.add_text_record("password", "s3cr3t", prefix="service")

        convert_registry_records(IServiceSettings, prefix="service")

        self.assertEqual(self.registry["service.password"], Secret("s3cr3t"))
        self.assertNotIn(f"{PREFIX}.password", self.registry)
