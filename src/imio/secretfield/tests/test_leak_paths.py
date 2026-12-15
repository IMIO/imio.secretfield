"""Tests of leak paths that are outside of this package."""

from imio.secretfield import Secret
from imio.secretfield.secret import MASK
from imio.secretfield.testing import IMIO_SECRETFIELD_INTEGRATION_TESTING
from imio.secretfield.testing import ISecretDoc
from imio.secretfield.testing import ISecretSettings
from plone.app.dexterity.textindexer.behavior import IDexterityTextIndexer
from plone.app.dexterity.textindexer.utils import no_longer_searchable
from plone.app.dexterity.textindexer.utils import searchable
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.dexterity.schema import SCHEMA_CACHE
from plone.dexterity.utils import createContentInContainer
from plone.dexterity.utils import iterSchemata
from plone.registry.interfaces import IRecordModifiedEvent
from plone.registry.interfaces import IRegistry
from plone.rfc822 import constructMessageFromSchemata
from plone.rfc822 import initializeObjectFromSchemata
from Products.CMFDiffTool.dexteritydiff import DexterityCompoundDiff
from zope.component import getGlobalSiteManager
from zope.component import getMultiAdapter
from zope.component import getUtility

import unittest

PREFIX = ISecretSettings.__identifier__


class TestLeakPaths(unittest.TestCase):

    layer = IMIO_SECRETFIELD_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        self.registry = getUtility(IRegistry)
        setRoles(self.portal, TEST_USER_ID, ["Manager"])

    def add_doc(self, id, password):
        return createContentInContainer(
            self.portal,
            "SecretDoc",
            id=id,
            title="Service account",
            password=Secret(password),
        )

    def indexed_words(self, doc):
        catalog = self.portal.portal_catalog
        path = "/".join(doc.getPhysicalPath())
        return catalog.getIndexDataForUID(path)["SearchableText"]

    def test_diff_reports_a_change_and_shows_no_plain_text(self):
        old = self.add_doc("old", "opensesame")
        new = self.add_doc("new", "abracadabra")

        diffs = DexterityCompoundDiff(old, new, None)

        (diff,) = (diff for diff in diffs if diff.field == "password")
        self.assertFalse(diff.same)
        text = diff.ndiff() + diff.inline_diff()
        self.assertIn(MASK, text)
        self.assertNotIn("opensesame", text)
        self.assertNotIn("abracadabra", text)

    def test_diff_reports_no_change_for_equal_secrets(self):
        old = self.add_doc("old", "opensesame")
        new = self.add_doc("new", "opensesame")

        diffs = DexterityCompoundDiff(old, new, None)

        (diff,) = (diff for diff in diffs if diff.field == "password")
        self.assertTrue(diff.same)

    def test_registry_listing_shows_no_plain_text(self):
        self.registry[f"{PREFIX}.password"] = Secret("opensesame")
        self.request.form["q"] = f"{PREFIX}.password"

        view = getMultiAdapter(
            (self.portal.portal_registry, self.request), name="configuration_registry"
        )
        html = view()

        self.assertIn(MASK, html)
        self.assertNotIn("opensesame", html)

    def test_searchable_text_holds_no_plain_text(self):
        doc = self.add_doc("doc", "opensesame")

        words = self.indexed_words(doc)

        self.assertIn("service", words)
        self.assertNotIn("opensesame", words)

    def test_searchable_text_of_a_searchable_field_holds_no_plain_text(self):
        fti = self.portal.portal_types.SecretDoc
        fti.behaviors += ("plone.textindexer",)
        SCHEMA_CACHE.invalidate("SecretDoc")
        searchable(ISecretDoc, "password")
        self.addCleanup(no_longer_searchable, ISecretDoc, "password")

        doc = self.add_doc("doc", "opensesame")

        self.assertTrue(IDexterityTextIndexer.providedBy(doc))
        self.assertNotIn("opensesame", self.indexed_words(doc))
        self.assertEqual(
            len(self.portal.portal_catalog(SearchableText="opensesame")), 0
        )

    def test_record_modified_event_shows_no_plain_text(self):
        self.registry[f"{PREFIX}.password"] = Secret("opensesame")
        events = []

        def record_event(event):
            events.append(event)

        site_manager = getGlobalSiteManager()
        site_manager.registerHandler(record_event, (IRecordModifiedEvent,))
        self.addCleanup(
            site_manager.unregisterHandler, record_event, (IRecordModifiedEvent,)
        )

        self.registry[f"{PREFIX}.password"] = Secret("abracadabra")

        (event,) = events
        text = f"{event!r} {event.oldValue!r} {event.newValue!r} {vars(event)}"
        self.assertIn(MASK, text)
        self.assertNotIn("opensesame", text)
        self.assertNotIn("abracadabra", text)

    def test_rfc822_message_leaves_the_secret_out_and_cannot_set_it(self):
        doc = self.add_doc("doc", "opensesame")

        message = constructMessageFromSchemata(doc, iterSchemata(doc))

        self.assertNotIn("password", message)
        self.assertNotIn("opensesame", message.as_string())
        message["password"] = MASK
        initializeObjectFromSchemata(doc, iterSchemata(doc), message)
        self.assertEqual(doc.password, Secret("opensesame"))
