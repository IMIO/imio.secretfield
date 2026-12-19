from imio.secretfield import Secret
from imio.secretfield import SecretField
from imio.secretfield.testing import IMIO_SECRETFIELD_FUNCTIONAL_TESTING
from imio.secretfield.testing import IMIO_SECRETFIELD_INTEGRATION_TESTING
from imio.secretfield.testing import ISecretSettings
from plone import api
from plone.app.registry.browser.controlpanel import RegistryEditForm
from plone.app.testing import setRoles
from plone.app.testing import SITE_OWNER_NAME
from plone.app.testing import SITE_OWNER_PASSWORD
from plone.app.testing import TEST_USER_ID
from plone.app.z3cform.interfaces import IPloneFormLayer
from plone.dexterity.browser.edit import DefaultEditForm
from plone.testing.zope import Browser
from z3c.form import field
from z3c.form import form
from z3c.form.interfaces import HIDDEN_MODE
from zope.interface import alsoProvides
from zope.interface import Interface
from zope.schema import Object

import transaction
import unittest

API_KEY = "sk-0123456789abcdef"
RECORD_PREFIX = ISecretSettings.__identifier__


class SecretSettingsForm(RegistryEditForm):
    """A control panel form over the registry records that hold secrets."""

    schema = ISecretSettings


class HiddenPasswordForm(SecretSettingsForm):
    """The control panel form, with the password widget in hidden mode."""

    def updateFields(self):
        super().updateFields()
        self.fields["password"].mode = HIDDEN_MODE


class IAccount(Interface):

    password = SecretField(title="Password", required=False)


class IAccountHolder(Interface):

    account = Object(title="Account", schema=IAccount, required=False)


class AccountHolderForm(form.Form):
    """A form with a secret field in an object field."""

    fields = field.Fields(IAccountHolder)
    ignoreContext = True


class TestSecretWidgetForms(unittest.TestCase):
    """The widget in forms that the test calls with a request."""

    layer = IMIO_SECRETFIELD_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        alsoProvides(self.request, IPloneFormLayer)
        setRoles(self.portal, TEST_USER_ID, ["Manager"])

    def set_record(self, name, text):
        api.portal.set_registry_record(name, Secret(text), interface=ISecretSettings)

    def get_record(self, name):
        return api.portal.get_registry_record(name, interface=ISecretSettings)

    def post(self, form_class, context, data):
        """Return the form, updated with the data of a POST request."""
        self.request.environ["REQUEST_METHOD"] = "POST"
        self.request.form.update(data)
        form = form_class(context, self.request)
        form.update()
        return form

    def save(self, form_class, context, data):
        """Return the form, after a click on its save button."""
        return self.post(form_class, context, {**data, "form.buttons.save": "Save"})

    def test_control_panel_shows_the_status_and_never_the_secret(self):
        self.set_record("password", "s3cr3t")
        self.set_record("api_key", API_KEY)
        form = SecretSettingsForm(self.portal, self.request)
        form.update()
        html = form.render()
        self.assertNotIn("s3cr3t", html)
        self.assertNotIn(API_KEY, html)
        self.assertIn("A value is stored.", html)
        self.assertIn("It ends with", html)
        self.assertIn("cdef", html)
        self.assertIn("Once saved, the value cannot be shown again.", html)
        for widget in form.widgets.values():
            self.assertEqual(widget.value, "")

    def test_control_panel_offers_delete_only_for_a_stored_optional_secret(self):
        self.set_record("password", "s3cr3t")
        self.set_record("token", "t0k3n")
        form = SecretSettingsForm(self.portal, self.request)
        form.update()
        html = form.render()
        self.assertIn('name="form.widgets.password-delete"', html)
        self.assertNotIn('name="form.widgets.api_key-delete"', html)
        self.assertNotIn('name="form.widgets.token-delete"', html)

    def test_control_panel_blank_input_keeps_and_writes_nothing(self):
        self.set_record("password", "s3cr3t")
        self.set_record("token", "t0k3n")
        form = self.post(
            SecretSettingsForm,
            self.portal,
            {
                "form.widgets.password-password": "",
                "form.widgets.api_key-password": "",
                "form.widgets.token-password": "",
            },
        )
        data, errors = form.extractData()
        self.assertEqual(errors, ())
        self.assertEqual(form.applyChanges(data), {})
        self.assertEqual(self.get_record("password"), Secret("s3cr3t"))
        self.assertIsNone(self.get_record("api_key"))
        self.assertEqual(self.get_record("token"), Secret("t0k3n"))

    def test_control_panel_typed_text_replaces(self):
        self.set_record("password", "s3cr3t")
        self.set_record("token", "t0k3n")
        form = self.save(
            SecretSettingsForm,
            self.portal,
            {
                "form.widgets.password-password": "  n3w-s3cr3t  ",
                "form.widgets.password-replace": "1",
                "form.widgets.api_key-password": "",
            },
        )
        self.assertEqual(form.widgets.errors, ())
        self.assertEqual(self.get_record("password"), Secret("n3w-s3cr3t"))
        self.assertIsNone(self.get_record("api_key"))
        self.assertEqual(self.get_record("token"), Secret("t0k3n"))
        self.assertEqual(form.widgets["password"].value, "")

    def test_control_panel_ticked_checkbox_deletes(self):
        self.set_record("password", "s3cr3t")
        self.set_record("token", "t0k3n")
        self.save(
            SecretSettingsForm,
            self.portal,
            {"form.widgets.password-password": "", "form.widgets.password-delete": "1"},
        )
        self.assertIsNone(self.get_record("password"))
        self.assertEqual(self.get_record("token"), Secret("t0k3n"))

    def test_control_panel_ignores_the_checkbox_of_a_required_secret(self):
        self.set_record("token", "t0k3n")
        form = self.save(
            SecretSettingsForm,
            self.portal,
            {"form.widgets.token-password": "", "form.widgets.token-delete": "1"},
        )
        self.assertEqual(form.widgets.errors, ())
        self.assertEqual(self.get_record("token"), Secret("t0k3n"))

    def test_control_panel_error_on_a_field_does_not_render_the_typed_text(self):
        self.set_record("api_key", API_KEY)
        form = self.save(
            SecretSettingsForm,
            self.portal,
            {
                "form.widgets.password-password": "s3cr3t",
                "form.widgets.token-password": "",
            },
        )
        html = form.render()
        self.assertEqual(len(form.widgets.errors), 1)
        self.assertIn("Required input is missing.", html)
        self.assertNotIn("s3cr3t", html)
        self.assertNotIn(API_KEY, html)
        self.assertEqual(form.widgets["password"].value, "")
        self.assertIsNone(self.get_record("password"))

    def test_hidden_widget_renders_no_value_and_keeps(self):
        self.set_record("password", "s3cr3t")
        self.set_record("token", "t0k3n")
        form = HiddenPasswordForm(self.portal, self.request)
        form.update()
        html = form.render()
        self.assertNotIn("s3cr3t", html)
        self.assertNotIn('id="form-widgets-password"', html)
        self.assertEqual(html.count("A value is stored."), 1)
        self.assertEqual(form.widgets["password"].value, "")
        form = self.save(
            HiddenPasswordForm, self.portal, {"form.widgets.token-password": ""}
        )
        self.assertEqual(form.widgets.errors, ())
        self.assertEqual(self.get_record("password"), Secret("s3cr3t"))

    def test_widget_absent_from_the_request_keeps(self):
        self.set_record("password", "s3cr3t")
        self.set_record("api_key", API_KEY)
        self.set_record("token", "t0k3n")
        form = self.save(SecretSettingsForm, self.portal, {})
        self.assertEqual(form.widgets.errors, ())
        self.assertEqual(self.get_record("password"), Secret("s3cr3t"))
        self.assertEqual(self.get_record("api_key"), Secret(API_KEY))
        self.assertEqual(self.get_record("token"), Secret("t0k3n"))

    def test_content_blank_input_does_not_mark_the_object_changed(self):
        doc = api.content.create(
            self.portal, "SecretDoc", "doc", title="Doc", password=Secret("s3cr3t")
        )
        transaction.savepoint(optimistic=True)
        self.assertFalse(doc._p_changed)
        form = self.post(
            DefaultEditForm,
            doc,
            {
                "form.widgets.IBasic.title": "Doc",
                "form.widgets.password-password": "",
                "form.widgets.api_key-password": "",
            },
        )
        data, errors = form.extractData()
        self.assertEqual(errors, ())
        self.assertEqual(form.applyChanges(data), {})
        self.assertFalse(doc._p_changed)
        self.assertEqual(doc.password, Secret("s3cr3t"))

    def test_secret_field_in_an_object_field_is_refused(self):
        nested = AccountHolderForm(self.portal, self.request)
        self.assertRaises(NotImplementedError, nested.update)


class TestSecretWidgetBrowser(unittest.TestCase):
    """The widget in the pages of a site, with a browser."""

    layer = IMIO_SECRETFIELD_FUNCTIONAL_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.portal_url = self.portal.absolute_url()
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        transaction.commit()
        self.browser = Browser(self.layer["app"])
        self.browser.handleErrors = False
        self.browser.addHeader(
            "Authorization", f"Basic {SITE_OWNER_NAME}:{SITE_OWNER_PASSWORD}"
        )

    def create(self, portal_type, **fields):
        doc = api.content.create(self.portal, portal_type, "doc", title="Doc", **fields)
        transaction.commit()
        return doc

    def edit(self, doc):
        self.browser.open(f"{doc.absolute_url()}/edit")

    def control(self, name):
        return self.browser.getControl(name=f"form.widgets.{name}")

    def save(self):
        self.browser.getControl(name="form.buttons.save").click()
        transaction.begin()

    def record_url(self, name):
        return f"{self.portal_url}/portal_registry/edit/{RECORD_PREFIX}.{name}"

    def set_record(self, name, text):
        api.portal.set_registry_record(name, Secret(text), interface=ISecretSettings)
        transaction.commit()

    def get_record(self, name):
        return api.portal.get_registry_record(name, interface=ISecretSettings)

    def test_add_form_stores_the_typed_text(self):
        self.browser.open(f"{self.portal_url}/++add++SecretDoc")
        html = self.browser.contents
        self.assertIn("Once saved, the value cannot be shown again.", html)
        self.assertNotIn("A value is stored.", html)
        self.assertNotIn('name="form.widgets.password-delete"', html)
        self.assertEqual(self.control("password-password").type, "password")
        self.control("IBasic.title").value = "Doc"
        self.control("password-password").value = "s3cr3t"
        self.save()
        doc = self.portal["secretdoc"]
        self.assertEqual(doc.password, Secret("s3cr3t"))
        self.assertIsNone(doc.api_key)
        self.assertNotIn("s3cr3t", self.browser.contents)

    def test_add_form_blank_input_stores_no_secret(self):
        self.browser.open(f"{self.portal_url}/++add++SecretDoc")
        self.control("IBasic.title").value = "Doc"
        self.control("password-password").value = "   "
        self.save()
        doc = self.portal["secretdoc"]
        self.assertIsNone(doc.password)
        self.assertIsNone(doc.api_key)

    def test_add_form_requires_a_required_secret(self):
        self.browser.open(f"{self.portal_url}/++add++RequiredSecretDoc")
        self.assertNotIn('name="form.widgets.token-delete"', self.browser.contents)
        self.control("IBasic.title").value = "Doc"
        self.save()
        self.assertIn("Required input is missing.", self.browser.contents)
        self.assertNotIn("requiredsecretdoc", self.portal)

    def test_edit_form_shows_the_status_and_never_the_secret(self):
        doc = self.create("SecretDoc", password=Secret("s3cr3t"))
        self.edit(doc)
        html = self.browser.contents
        self.assertNotIn("s3cr3t", html)
        self.assertIn("A value is stored.", html)
        self.assertIn("Once saved, the value cannot be shown again.", html)
        self.assertNotIn("It ends with", html)
        self.assertEqual(self.control("password-password").value, "")
        self.assertEqual(self.control("password-password").type, "password")
        self.assertIn('autocomplete="new-password"', html)
        self.assertIn('name="form.widgets.password-delete"', html)
        self.assertNotIn('name="form.widgets.api_key-delete"', html)

    def test_edit_form_shows_the_hint_when_the_field_asks_for_one(self):
        doc = self.create(
            "SecretDoc", password=Secret(API_KEY), api_key=Secret(API_KEY)
        )
        self.edit(doc)
        html = self.browser.contents
        self.assertNotIn(API_KEY, html)
        self.assertEqual(html.count("It ends with"), 1)
        self.assertEqual(html.count("cdef"), 2)

    def test_edit_form_shows_no_hint_for_a_short_secret(self):
        doc = self.create("SecretDoc", api_key=Secret("s3cr3t"))
        self.edit(doc)
        html = self.browser.contents
        self.assertIn("A value is stored.", html)
        self.assertNotIn("It ends with", html)
        self.assertNotIn("cr3t", html)

    def test_edit_form_blank_input_keeps(self):
        doc = self.create("SecretDoc", password=Secret("s3cr3t"))
        modified = doc.modified()
        self.edit(doc)
        self.save()
        self.assertEqual(doc.password, Secret("s3cr3t"))
        self.assertIsNone(doc.api_key)
        self.assertEqual(doc.modified(), modified)
        self.assertNotIn("s3cr3t", self.browser.contents)

    def test_edit_form_whitespace_keeps(self):
        doc = self.create("SecretDoc", password=Secret("s3cr3t"))
        self.edit(doc)
        self.control("password-password").value = "   "
        self.save()
        self.assertEqual(doc.password, Secret("s3cr3t"))

    def test_edit_form_typed_text_replaces_without_the_surrounding_whitespace(self):
        doc = self.create("SecretDoc", password=Secret("s3cr3t"))
        self.edit(doc)
        self.control("password-replace").getControl(value="1").selected = True
        self.control("password-password").value = "  n3w-s3cr3t  "
        self.save()
        self.assertEqual(doc.password, Secret("n3w-s3cr3t"))
        self.assertNotIn("s3cr3t", self.browser.contents)

    def test_edit_form_ticked_checkbox_deletes(self):
        doc = self.create(
            "SecretDoc", password=Secret("s3cr3t"), api_key=Secret(API_KEY)
        )
        self.edit(doc)
        self.control("password-delete").getControl(value="1").selected = True
        self.save()
        self.assertIsNone(doc.password)
        self.assertEqual(doc.api_key, Secret(API_KEY))

    def test_edit_form_typed_text_wins_over_the_ticked_checkbox(self):
        doc = self.create("SecretDoc", password=Secret("s3cr3t"))
        self.edit(doc)
        self.control("password-replace").getControl(value="1").selected = True
        self.control("password-password").value = "n3w-s3cr3t"
        self.control("password-delete").getControl(value="1").selected = True
        self.save()
        self.assertEqual(doc.password, Secret("n3w-s3cr3t"))

    def test_edit_form_error_on_another_field_renders_no_secret(self):
        doc = self.create("SecretDoc", password=Secret("s3cr3t"))
        self.edit(doc)
        self.control("IBasic.title").value = ""
        self.control("api_key-password").value = API_KEY
        self.save()
        html = self.browser.contents
        self.assertIn("Required input is missing.", html)
        self.assertNotIn("s3cr3t", html)
        self.assertNotIn(API_KEY, html)
        self.assertEqual(self.control("api_key-password").value, "")
        self.assertEqual(doc.password, Secret("s3cr3t"))
        self.assertIsNone(doc.api_key)

    def test_edit_form_blank_input_keeps_a_required_secret(self):
        doc = self.create("RequiredSecretDoc", token=Secret("t0k3n"))
        self.edit(doc)
        html = self.browser.contents
        self.assertIn("A value is stored.", html)
        self.assertNotIn('name="form.widgets.token-delete"', html)
        self.save()
        self.assertNotIn("Required input is missing.", self.browser.contents)
        self.assertEqual(self.browser.url, doc.absolute_url())
        self.assertEqual(doc.token, Secret("t0k3n"))

    def test_view_shows_only_the_status(self):
        doc = self.create(
            "SecretDoc", password=Secret("s3cr3t"), api_key=Secret(API_KEY)
        )
        self.browser.open(f"{doc.absolute_url()}/view")
        html = self.browser.contents
        self.assertNotIn("s3cr3t", html)
        self.assertNotIn(API_KEY, html)
        self.assertIn("A value is stored.", html)
        self.assertEqual(html.count("It ends with"), 1)
        self.assertEqual(html.count("cdef"), 2)
        self.assertNotIn('type="password"', html)
        self.assertNotIn('name="form.widgets.password-delete"', html)

    def test_view_shows_that_no_value_is_stored(self):
        doc = self.create("SecretDoc")
        self.browser.open(f"{doc.absolute_url()}/view")
        html = self.browser.contents
        self.assertEqual(html.count("No value is stored."), 3)
        self.assertNotIn("A value is stored.", html)

    def test_record_edit_view_shows_the_status_and_never_the_secret(self):
        self.set_record("api_key", API_KEY)
        self.browser.open(self.record_url("api_key"))
        html = self.browser.contents
        self.assertNotIn(API_KEY, html)
        self.assertIn("It ends with", html)
        self.assertIn("cdef", html)
        self.assertEqual(self.control("value-password").value, "")
        self.assertIn('name="form.widgets.value-delete"', html)

    def test_record_edit_view_blank_input_keeps(self):
        self.set_record("password", "s3cr3t")
        self.browser.open(self.record_url("password"))
        self.save()
        self.assertEqual(self.get_record("password"), Secret("s3cr3t"))
        self.assertNotIn("s3cr3t", self.browser.contents)

    def test_record_edit_view_typed_text_replaces(self):
        self.set_record("password", "s3cr3t")
        self.browser.open(self.record_url("password"))
        self.control("value-replace").getControl(value="1").selected = True
        self.control("value-password").value = "n3w-s3cr3t"
        self.save()
        self.assertEqual(self.get_record("password"), Secret("n3w-s3cr3t"))
        self.assertNotIn("s3cr3t", self.browser.contents)

    def test_record_edit_view_ticked_checkbox_deletes(self):
        self.set_record("password", "s3cr3t")
        self.browser.open(self.record_url("password"))
        self.control("value-delete").getControl(value="1").selected = True
        self.save()
        self.assertIsNone(self.get_record("password"))

    def test_record_edit_view_requires_a_required_secret(self):
        self.browser.open(self.record_url("token"))
        self.assertNotIn('name="form.widgets.value-delete"', self.browser.contents)
        self.save()
        self.assertIn("Required input is missing.", self.browser.contents)
        self.assertIsNone(self.get_record("token"))

    def test_record_edit_view_blank_input_keeps_a_required_secret(self):
        self.set_record("token", "t0k3n")
        self.browser.open(self.record_url("token"))
        self.assertNotIn('name="form.widgets.value-delete"', self.browser.contents)
        self.save()
        self.assertNotIn("Required input is missing.", self.browser.contents)
        self.assertEqual(self.get_record("token"), Secret("t0k3n"))

    def test_url_to_a_secret_gives_no_plain_text(self):
        doc = self.create(
            "SecretDoc", password=Secret("s3cr3t"), api_key=Secret(API_KEY)
        )
        self.set_record("password", "r3g1stry")
        self.browser.handleErrors = True
        self.browser.raiseHttpErrors = False
        record = f"{self.portal_url}/portal_registry/{RECORD_PREFIX}.password"
        for url in (
            f"{doc.absolute_url()}/password",
            f"{doc.absolute_url()}/password/reveal",
            f"{doc.absolute_url()}/api_key/hint?length:int=4",
            f"{record}/reveal",
            f"{record}/value/reveal",
        ):
            self.browser.open(url)
            self.assertIn(self.browser.headers["Status"][:3], ("403", "404"), url)
            body = self.browser.contents
            if isinstance(body, bytes):
                body = body.decode()
            for text in ("s3cr3t", "r3g1stry", API_KEY[-4:]):
                self.assertNotIn(text, body, url)
