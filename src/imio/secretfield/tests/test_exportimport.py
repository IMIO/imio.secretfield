"""Tests of the GenericSetup export and import of secret records."""

from imio.secretfield import Secret
from imio.secretfield.registry import PersistentSecretField
from imio.secretfield.secret import MASK
from imio.secretfield.testing import IMIO_SECRETFIELD_INTEGRATION_TESTING
from imio.secretfield.testing import ISecretSettings
from lxml import etree
from pathlib import Path
from plone.app.registry.exportimport.handler import exportRegistry
from plone.app.registry.exportimport.handler import importRegistry
from plone.registry.interfaces import IRegistry
from Products.GenericSetup.context import DirectoryExportContext
from Products.GenericSetup.context import DirectoryImportContext
from zope.component import getUtility

import logging
import tempfile
import unittest

PREFIX = ISecretSettings.__identifier__
PASSWORD = f"{PREFIX}.password"
API_KEY = f"{PREFIX}.api_key"
TOKEN = f"{PREFIX}.token"


class TestRegistryExportImport(unittest.TestCase):

    layer = IMIO_SECRETFIELD_INTEGRATION_TESTING

    def setUp(self):
        self.setup_tool = self.layer["portal"].portal_setup
        self.registry = getUtility(IRegistry)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.profile = Path(directory.name)

    def export_registry(self):
        """Run the export step. Return the XML text and the log notes."""
        context = DirectoryExportContext(self.setup_tool, str(self.profile))
        exportRegistry(context)
        xml = (self.profile / "registry.xml").read_text(encoding="utf-8")
        return xml, context.listNotes()

    def import_registry(self, xml):
        """Run the import step on a profile that holds the XML text."""
        (self.profile / "registry.xml").write_text(xml, encoding="utf-8")
        importRegistry(DirectoryImportContext(self.setup_tool, str(self.profile)))

    def exported_record(self, xml, name):
        (node,) = etree.fromstring(xml.encode()).xpath(f"record[@name='{name}']")
        return node

    def exported_secret_settings(self, xml):
        """Return a registry document with the exported secret settings only.

        The test site cannot import all the exported records of Plone.
        """
        document = etree.Element("registry")
        document.extend(
            etree.fromstring(xml.encode()).xpath(f"record[@interface='{PREFIX}']")
        )
        return etree.tostring(document, encoding="unicode")

    def test_export_writes_a_blank_value_for_a_secret(self):
        self.registry[PASSWORD] = Secret("s3cr3t")

        xml, _ = self.export_registry()

        self.assertNotIn("s3cr3t", xml)
        self.assertNotIn(MASK, xml)
        self.assertIsNone(self.exported_record(xml, PASSWORD).find("value").text)

    def test_export_writes_the_field_with_its_properties(self):
        xml, notes = self.export_registry()

        field = self.exported_record(xml, API_KEY).find("field")
        self.assertEqual(
            field.get("type"), "imio.secretfield.registry.PersistentSecretField"
        )
        self.assertEqual(field.findtext("title"), "API key")
        self.assertEqual(field.findtext("required"), "False")
        self.assertEqual(field.findtext("hint_length"), "4")
        warnings = [note for note in notes if note[0] >= logging.WARNING]
        self.assertEqual(
            [note for note in warnings if "PersistentSecretField" in note[2]], []
        )

    def test_import_reads_the_field_element(self):
        self.import_registry("""
            <registry>
              <record name="imio.secretfield.tests.service_key">
                <field type="imio.secretfield.registry.PersistentSecretField">
                  <title>Service key</title>
                  <required>False</required>
                  <hint_length>2</hint_length>
                </field>
              </record>
            </registry>
            """)

        record = self.registry.records["imio.secretfield.tests.service_key"]
        self.assertIsInstance(record.field, PersistentSecretField)
        self.assertEqual(record.field.title, "Service key")
        self.assertFalse(record.field.required)
        self.assertEqual(record.field.hint_length, 2)
        self.assertIsNone(record.value)

    def test_import_stores_the_value_as_a_secret(self):
        self.import_registry(f"""
            <registry>
              <records interface="{PREFIX}">
                <value key="password">s3cr3t</value>
              </records>
            </registry>
            """)

        self.assertEqual(self.registry[PASSWORD], Secret("s3cr3t"))

    def test_import_of_records_without_values_keeps_the_secrets(self):
        self.registry[PASSWORD] = Secret("s3cr3t")
        self.registry[TOKEN] = Secret("t0k3n-value")

        self.import_registry(f"""
            <registry>
              <records interface="{PREFIX}" />
            </registry>
            """)

        self.assertEqual(self.registry[PASSWORD], Secret("s3cr3t"))
        self.assertEqual(self.registry[TOKEN], Secret("t0k3n-value"))
        self.assertIsNone(self.registry[API_KEY])

    def test_import_of_an_export_deletes_the_secrets(self):
        # An export holds blank values, and a blank value means no secret.
        self.registry[PASSWORD] = Secret("s3cr3t")
        self.registry[TOKEN] = Secret("t0k3n-value")
        xml, _ = self.export_registry()

        self.import_registry(self.exported_secret_settings(xml))

        self.assertIsNone(self.registry[PASSWORD])
        self.assertIsNone(self.registry[TOKEN])
        field = self.registry.records[API_KEY].field
        self.assertIsInstance(field, PersistentSecretField)
        self.assertEqual(field.hint_length, 4)
