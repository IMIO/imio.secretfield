"""The form widget of the secret field."""

from imio.secretfield import _
from imio.secretfield.interfaces import ISecretField
from imio.secretfield.interfaces import ISecretWidget
from imio.secretfield.secret import Secret
from importlib.metadata import version
from z3c.form.browser.widget import HTMLTextInputWidget
from z3c.form.converter import BaseDataConverter
from z3c.form.interfaces import IContextAware
from z3c.form.interfaces import IDataManager
from z3c.form.interfaces import IFieldWidget
from z3c.form.interfaces import IFormLayer
from z3c.form.interfaces import IObjectWidget
from z3c.form.interfaces import NO_VALUE
from z3c.form.widget import FieldWidget
from z3c.form.widget import Widget
from zope.component import adapter
from zope.component import getMultiAdapter
from zope.component.hooks import getSite
from zope.i18n import translate
from zope.interface import implementer
from zope.interface import implementer_only

# The widget extracts this value when the editor asks to delete the secret.
DELETE = object()

# The version in the resource URLs makes browsers get the new files after an upgrade.
VERSION = version("imio.secretfield")


@implementer_only(ISecretWidget)
class SecretWidget(HTMLTextInputWidget, Widget):
    """A widget that shows the status of a secret field, never the secret."""

    klass = "secret-widget-input"

    @property
    def password_name(self):
        """The name of the input in the request.

        Zope hides the request values whose name contains "passw" when it
        writes a request to the error log.
        """
        return f"{self.name}-password"

    @property
    def delete_name(self):
        """The name of the delete checkbox in the request."""
        return f"{self.name}-delete"

    @property
    def replace_name(self):
        """The name of the replace checkbox in the request."""
        return f"{self.name}-replace"

    def stored_secret(self):
        """Return the stored Secret, or None when no secret is stored."""
        if self.ignoreContext or not IContextAware.providedBy(self):
            return None
        manager = getMultiAdapter((self.context, self.field), IDataManager)
        return manager.query(None)

    @property
    def status(self):
        """The text that tells if a value is stored, with the hint."""
        secret = self.stored_secret()
        if secret is None:
            return _("No value is stored.")
        hint = secret.hint(self.field.hint_length)
        if hint:
            return _(
                'A value is stored. It ends with "${hint}".',
                mapping={"hint": hint},
            )
        return _("A value is stored.")

    @property
    def hint(self):
        """The hint of the stored secret, or an empty text."""
        secret = self.stored_secret()
        if secret is None:
            return ""
        return secret.hint(self.field.hint_length)

    @property
    def state(self):
        """The state of the widget: empty, locked, replacing or deleting.

        After an error in the form, the widget keeps the action of the editor.
        """
        if self.stored_secret() is None:
            return "empty"
        value = self.extract()
        if value is DELETE:
            return "deleting"
        if value:
            return "replacing"
        return "locked"

    @property
    def typed_text_dropped(self):
        """True when the form shows again and drops a typed value that counts."""
        value = self.extract()
        return value is not DELETE and bool(value)

    @property
    def placeholder(self):
        """The placeholder of the input."""
        if self.stored_secret() is None:
            return translate(_("Type or paste the value"), context=self.request)
        return translate(_("New value"), context=self.request)

    def resource(self, name):
        """Return the URL of a static file of the widget."""
        return (
            f"{getSite().absolute_url()}/++plone++imio.secretfield/{name}?v={VERSION}"
        )

    @property
    def can_delete(self):
        """True when the editor can ask to delete the stored secret."""
        return not self.field.required and self.stored_secret() is not None

    def update(self):
        if IObjectWidget.providedBy(self.form):
            # The widgets of an object field have no context. The widget
            # cannot find the stored secret, and each save deletes it.
            raise NotImplementedError(
                "A secret field cannot be in an object field or a datagrid row."
            )
        super().update()
        # The text from the request must not stay on the widget.
        self.value = ""

    def extract(self, default=NO_VALUE):
        """Return the typed text, DELETE, or an empty text.

        An empty text means keep. The result is never NO_VALUE, because the
        form gives the missing value to a field whose widget has no value.
        A widget that is not in the request then keeps the stored secret.

        When a secret is stored, the typed text counts only with the replace
        checkbox. The input stays in the form when the editor closes it.
        """
        text = self.request.get(self.password_name, "").strip()
        if text and (self.replace_name in self.request or self.stored_secret() is None):
            return text
        if self.delete_name in self.request and not self.field.required:
            return DELETE
        return ""


@adapter(ISecretField, IFormLayer)
@implementer(IFieldWidget)
def SecretFieldWidget(field, request):
    """Return the widget of a secret field."""
    return FieldWidget(field, SecretWidget(request))


@adapter(ISecretField, ISecretWidget)
class SecretDataConverter(BaseDataConverter):
    """Convert between the value of a secret field and of its widget."""

    def toWidgetValue(self, value):
        """Return an empty text. The widget never gets the secret."""
        return ""

    def toFieldValue(self, value):
        """Return the value that the field must hold after the submit.

        For keep, return the stored secret. The form then finds no change,
        and it does not write the field.
        """
        if value is DELETE:
            return self.field.missing_value
        if value:
            return Secret(value)
        secret = self.widget.stored_secret()
        if secret is None:
            return self.field.missing_value
        return secret
