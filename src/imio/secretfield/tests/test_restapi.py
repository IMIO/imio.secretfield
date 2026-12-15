from imio.secretfield import Secret
from imio.secretfield.secret import MASK
from imio.secretfield.testing import IMIO_SECRETFIELD_RESTAPI_TESTING
from imio.secretfield.testing import ISecretSettings
from plone.app.testing import setRoles
from plone.app.testing import SITE_OWNER_NAME
from plone.app.testing import SITE_OWNER_PASSWORD
from plone.app.testing import TEST_USER_ID
from plone.dexterity.utils import createContentInContainer
from plone.registry.interfaces import IRegistry
from plone.restapi.controlpanels import IControlpanel
from plone.restapi.controlpanels import RegistryConfigletPanel
from plone.restapi.interfaces import IControlpanelLayer
from zope.component import getGlobalSiteManager
from zope.component import getUtility
from zope.interface import Interface

import requests
import transaction
import unittest

PREFIX = ISecretSettings.__identifier__
STORED = "s3cr3t"
SHARED = "sh4r3d-k3y"
SENT = "0th3r-v4lue"


class SecretSettingsPanel(RegistryConfigletPanel):
    """A control panel for the registry records of ISecretSettings."""

    schema = ISecretSettings
    schema_prefix = PREFIX
    title = "Secret settings"
    group = "Add-on Configuration"


class TestRestapi(unittest.TestCase):
    """A secret field with rest_api is a normal field of the REST API.

    The REST API does not know a secret field without rest_api.
    """

    layer = IMIO_SECRETFIELD_RESTAPI_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.registry = getUtility(IRegistry)
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        # The shared_key fields have rest_api. The api_key fields hold no
        # secret.
        self.doc = createContentInContainer(
            self.portal,
            "SecretDoc",
            id="doc",
            title="Doc",
            password=Secret(STORED),
            shared_key=Secret(SHARED),
        )
        self.required_doc = createContentInContainer(
            self.portal,
            "RequiredSecretDoc",
            id="required-doc",
            title="Required doc",
            token=Secret(STORED),
        )
        self.registry[f"{PREFIX}.password"] = Secret(STORED)
        self.registry[f"{PREFIX}.shared_key"] = Secret(SHARED)
        self.registry[f"{PREFIX}.token"] = Secret(STORED)
        panel = (
            SecretSettingsPanel,
            (Interface, IControlpanelLayer),
            IControlpanel,
            "secret-settings",
        )
        sm = getGlobalSiteManager()
        sm.registerAdapter(*panel)
        self.addCleanup(sm.unregisterAdapter, *panel)
        transaction.commit()

        self.session = requests.Session()
        self.session.auth = (SITE_OWNER_NAME, SITE_OWNER_PASSWORD)
        self.session.headers["Accept"] = "application/json"
        self.addCleanup(self.session.close)
        self.portal_url = self.portal.absolute_url()
        self.doc_url = self.doc.absolute_url()
        self.required_doc_url = self.required_doc.absolute_url()
        self.panel_url = f"{self.portal_url}/@controlpanels/secret-settings"
        self.registry_url = f"{self.portal_url}/@registry"

    def stored(self, context, name):
        """Return the value that the database holds for a field of a content item."""
        transaction.begin()
        return getattr(context, name)

    def stored_record(self, name):
        """Return the value that the database holds for a registry record.

        The registry keeps a cache of the values on the request. The record
        does not use this cache.
        """
        transaction.begin()
        return self.registry.records[f"{PREFIX}.{name}"].value

    def assert_no_secret(self, response, *plain_texts):
        """Check that a response holds no mask and none of the plain texts."""
        self.assertNotIn(MASK, response.text)
        for plain_text in (STORED, *plain_texts):
            self.assertNotIn(plain_text, response.text)

    # Read

    def test_content_get_does_not_hold_a_field_without_rest_api(self):
        response = self.session.get(self.doc_url)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("password", response.json())
        self.assertNotIn("api_key", response.json())
        self.assert_no_secret(response)

    def test_content_get_gives_the_plain_text_for_a_field_with_rest_api(self):
        response = self.session.get(self.doc_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["shared_key"], SHARED)

    def test_content_get_gives_null_for_no_secret_in_a_field_with_rest_api(self):
        self.doc.shared_key = None
        transaction.commit()
        response = self.session.get(self.doc_url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("shared_key", response.json())
        self.assertIsNone(response.json()["shared_key"])

    def test_content_get_gives_null_for_a_plain_text_that_is_not_converted(self):
        # An adopter converts the stored plain texts in an upgrade step.
        self.doc.shared_key = SHARED
        transaction.commit()
        response = self.session.get(self.doc_url)
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["shared_key"])
        self.assert_no_secret(response, SHARED)

    def test_search_with_fullobjects_gives_the_same_values_as_content_get(self):
        response = self.session.get(
            f"{self.portal_url}/@search",
            params={"portal_type": "SecretDoc", "fullobjects": "1"},
        )
        self.assertEqual(response.status_code, 200)
        (item,) = response.json()["items"]
        self.assertNotIn("password", item)
        self.assertEqual(item["shared_key"], SHARED)
        self.assert_no_secret(response)

    def test_types_schema_shows_each_secret_field_without_a_value(self):
        # plone.restapi has no hook that leaves a field out of this schema.
        response = self.session.get(f"{self.portal_url}/@types/SecretDoc")
        self.assertEqual(response.status_code, 200)
        properties = response.json()["properties"]
        self.assertEqual(properties["password"]["title"], "Password")
        self.assertNotIn("default", properties["password"])
        self.assertEqual(properties["shared_key"]["title"], "Shared key")
        self.assert_no_secret(response, SHARED)

    def test_controlpanel_get_gives_the_plain_text_only_with_rest_api(self):
        # A control panel cannot leave a field out. It gives null.
        response = self.session.get(self.panel_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["data"],
            {"password": None, "api_key": None, "shared_key": SHARED, "token": None},
        )
        self.assert_no_secret(response)

    def test_registry_record_get_gives_null_with_and_without_rest_api(self):
        for name in ("password", "api_key", "shared_key"):
            response = self.session.get(f"{self.registry_url}/{PREFIX}.{name}")
            self.assertEqual(response.status_code, 200)
            self.assertIsNone(response.json())
            self.assert_no_secret(response, SHARED)

    def test_registry_listing_gives_null_with_and_without_rest_api(self):
        # The first page of the full listing holds the records of the test.
        for params in ({}, {"q": PREFIX}):
            response = self.session.get(self.registry_url, params=params)
            self.assertEqual(response.status_code, 200)
            values = {
                item["name"]: item["value"]
                for item in response.json()["items"]
                if item["name"].startswith(PREFIX)
            }
            self.assertEqual(
                values,
                {
                    f"{PREFIX}.password": None,
                    f"{PREFIX}.api_key": None,
                    f"{PREFIX}.shared_key": None,
                    f"{PREFIX}.token": None,
                },
            )
            self.assert_no_secret(response, SHARED)

    # Write on a content item

    def test_content_patch_ignores_a_field_without_rest_api(self):
        for value in (SENT, "", None, 12):
            response = self.session.patch(
                self.doc_url,
                json={"title": "New title", "password": value},
                headers={"Prefer": "return=representation"},
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["title"], "New title")
            self.assertNotIn("password", response.json())
            self.assert_no_secret(response, SENT)
            self.assertEqual(self.stored(self.doc, "password"), Secret(STORED))

    def test_content_patch_ignores_a_required_field_without_rest_api(self):
        for value in (SENT, "", None, 12):
            response = self.session.patch(self.required_doc_url, json={"token": value})
            self.assertEqual(response.status_code, 204)
            self.assertEqual(self.stored(self.required_doc, "token"), Secret(STORED))

    def test_content_get_body_sent_back_keeps_each_secret(self):
        body = self.session.get(self.doc_url).json()
        response = self.session.patch(self.doc_url, json=body)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.stored(self.doc, "password"), Secret(STORED))
        self.assertEqual(self.stored(self.doc, "shared_key"), Secret(SHARED))

    def test_content_patch_with_a_text_replaces_a_secret_with_rest_api(self):
        response = self.session.patch(
            self.doc_url,
            json={"shared_key": SENT},
            headers={"Prefer": "return=representation"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["shared_key"], SENT)
        self.assertEqual(self.stored(self.doc, "shared_key"), Secret(SENT))
        self.assertEqual(self.stored(self.doc, "password"), Secret(STORED))

    def test_content_patch_null_or_empty_text_deletes_a_secret_with_rest_api(self):
        for value in (None, ""):
            self.doc.shared_key = Secret(SHARED)
            transaction.commit()
            response = self.session.patch(self.doc_url, json={"shared_key": value})
            self.assertEqual(response.status_code, 204)
            self.assertIsNone(self.stored(self.doc, "shared_key"))

    def test_content_patch_with_a_wrong_type_is_refused_with_rest_api(self):
        for value in (12, {"value": SENT}):
            response = self.session.patch(self.doc_url, json={"shared_key": value})
            self.assertEqual(response.status_code, 400)
            self.assert_no_secret(response, SHARED, SENT)
            self.assertEqual(self.stored(self.doc, "shared_key"), Secret(SHARED))

    def test_content_post_sets_only_a_secret_with_rest_api(self):
        response = self.session.post(
            self.portal_url,
            json={
                "@type": "SecretDoc",
                "id": "new-doc",
                "title": "New doc",
                "password": SENT,
                "shared_key": SHARED,
            },
        )
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.json())
        self.assertEqual(response.json()["shared_key"], SHARED)
        self.assert_no_secret(response, SENT)
        transaction.begin()
        self.assertIsNone(self.portal["new-doc"].password)
        self.assertEqual(self.portal["new-doc"].shared_key, Secret(SHARED))

    def test_content_post_fails_for_a_required_field_without_rest_api(self):
        item = {"@type": "RequiredSecretDoc", "id": "new-doc", "title": "New doc"}
        for data in (item, {**item, "token": SENT}):
            response = self.session.post(self.portal_url, json=data)
            self.assertEqual(response.status_code, 400)
            self.assert_no_secret(response, SENT)
            transaction.begin()
            self.assertNotIn("new-doc", self.portal)

    # Write on a control panel

    def test_controlpanel_patch_without_the_field_keeps_the_secret(self):
        response = self.session.patch(self.panel_url, json={})
        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.stored_record("password"), Secret(STORED))

    def test_controlpanel_patch_is_refused_for_a_field_without_rest_api(self):
        for name in ("password", "token"):
            for value in (SENT, "", None, 12):
                response = self.session.patch(self.panel_url, json={name: value})
                self.assertEqual(response.status_code, 400)
                self.assertIn(
                    "The REST API cannot set this field.", response.json()["message"]
                )
                self.assert_no_secret(response, SENT)
                self.assertEqual(self.stored_record(name), Secret(STORED))

    def test_controlpanel_get_data_sent_back_is_refused(self):
        # The data hold null for each field without rest_api.
        data = self.session.get(self.panel_url).json()["data"]
        response = self.session.patch(self.panel_url, json=data)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.stored_record("password"), Secret(STORED))
        self.assertEqual(self.stored_record("shared_key"), Secret(SHARED))
        self.assertEqual(self.stored_record("token"), Secret(STORED))

    def test_controlpanel_patch_with_a_text_replaces_a_secret_with_rest_api(self):
        response = self.session.patch(self.panel_url, json={"shared_key": SENT})
        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.stored_record("shared_key"), Secret(SENT))
        self.assertEqual(self.stored_record("password"), Secret(STORED))

    def test_controlpanel_patch_null_or_empty_text_deletes_a_secret_with_rest_api(self):
        for value in (None, ""):
            self.registry[f"{PREFIX}.shared_key"] = Secret(SHARED)
            transaction.commit()
            response = self.session.patch(self.panel_url, json={"shared_key": value})
            self.assertEqual(response.status_code, 204)
            self.assertIsNone(self.stored_record("shared_key"))

    def test_controlpanel_patch_with_a_wrong_type_is_refused_with_rest_api(self):
        response = self.session.patch(self.panel_url, json={"shared_key": 12})
        self.assertEqual(response.status_code, 400)
        self.assert_no_secret(response, SHARED)
        self.assertEqual(self.stored_record("shared_key"), Secret(SHARED))

    # Write on a registry record

    def test_registry_patch_with_a_text_fails_and_keeps_the_secret(self):
        # The registry refuses a value that is not a Secret. plone.restapi
        # does not catch this error. The answer shows the value of the request.
        for value in (SENT, "", 12):
            response = self.session.patch(
                self.registry_url, json={f"{PREFIX}.password": value}
            )
            self.assertEqual(response.status_code, 500)
            self.assertEqual(response.json()["type"], "WrongType")
            self.assert_no_secret(response)
            self.assertEqual(self.stored_record("password"), Secret(STORED))

    def test_registry_patch_with_null_deletes_the_secret(self):
        # The registry does not validate null. It deletes a required secret.
        for name in ("password", "token"):
            response = self.session.patch(
                self.registry_url, json={f"{PREFIX}.{name}": None}
            )
            self.assertEqual(response.status_code, 204)
            self.assertIsNone(self.stored_record(name))
