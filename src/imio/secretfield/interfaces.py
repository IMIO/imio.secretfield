"""Interfaces of the secret field and of its widget."""

from imio.secretfield import _
from z3c.form.interfaces import IWidget
from zope.schema import Bool
from zope.schema import Int
from zope.schema.interfaces import IField


class ISecretField(IField):
    """A field that holds a Secret, or None when no secret is stored."""

    hint_length = Int(
        title=_("Hint length"),
        description=_(
            "The number of characters at the end of the secret that the "
            "status shows. With 0, the status shows no hint."
        ),
        default=0,
        min=0,
    )

    rest_api = Bool(
        title=_("Available in the REST API"),
        description=_(
            "With this option, the REST API handles the field like each other "
            "field: it gives the plain text and it accepts a new value. "
            "Without it, the REST API does not know the field."
        ),
        default=False,
    )


class ISecretWidget(IWidget):
    """A widget that never shows the stored secret."""
