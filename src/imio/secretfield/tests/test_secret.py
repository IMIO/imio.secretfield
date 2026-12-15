from imio.secretfield import Secret
from imio.secretfield import SecretField
from imio.secretfield.registry import PersistentSecretField
from imio.secretfield.testing import IMIO_SECRETFIELD_INTEGRATION_TESTING
from imio.secretfield.testing import ISecretSettings
from plone import api
from plone.registry.interfaces import IRegistry
from zope.component import getUtility
from zope.schema.interfaces import RequiredMissing
from zope.schema.interfaces import WrongType

import copy
import pickle
import unittest


class TestSecret(unittest.TestCase):

    def test_reveal_returns_the_plain_text(self):
        self.assertEqual(Secret("s3cr3t").reveal(), "s3cr3t")

    def test_printed_secret_shows_the_mask(self):
        secret = Secret("s3cr3t")
        for text in (str(secret), repr(secret), f"{secret}", "%s" % secret):
            self.assertNotIn("s3cr3t", text)
            self.assertIn("********", text)

    def test_secret_always_holds_a_value(self):
        self.assertRaises(ValueError, Secret, "")
        self.assertRaises(TypeError, Secret, None)
        self.assertRaises(TypeError, Secret, b"s3cr3t")
        self.assertTrue(Secret("s3cr3t"))

    def test_secrets_compare_by_value(self):
        self.assertEqual(Secret("s3cr3t"), Secret("s3cr3t"))
        self.assertNotEqual(Secret("s3cr3t"), Secret("other"))
        self.assertNotEqual(Secret("s3cr3t"), "s3cr3t")
        self.assertNotEqual(Secret("s3cr3t"), None)
        self.assertEqual(hash(Secret("s3cr3t")), hash(Secret("s3cr3t")))

    def test_secrets_with_a_lone_surrogate_compare(self):
        self.assertEqual(Secret("\ud800abc"), Secret("\ud800abc"))
        self.assertNotEqual(Secret("\ud800abc"), Secret("s3cr3t"))

    def test_secret_cannot_change(self):
        secret = Secret("s3cr3t")
        with self.assertRaises(AttributeError):
            secret._value = "other"
        with self.assertRaises(AttributeError):
            del secret._value

    def test_secret_is_not_callable(self):
        self.assertFalse(callable(Secret("s3cr3t")))

    def test_secret_keeps_its_value_in_a_pickle_and_in_a_copy(self):
        secret = Secret("s3cr3t")
        self.assertEqual(pickle.loads(pickle.dumps(secret)), secret)
        self.assertEqual(copy.deepcopy(secret), secret)

    def test_hint_shows_the_last_characters(self):
        self.assertEqual(Secret("sk-0123456789abcdef").hint(4), "cdef")

    def test_hint_is_empty_when_it_is_more_than_half_of_the_value(self):
        self.assertEqual(Secret("1234567").hint(4), "")
        self.assertEqual(Secret("12345678").hint(4), "5678")
        self.assertEqual(Secret("s3cr3t").hint(0), "")


class TestSecretField(unittest.TestCase):

    def test_field_accepts_a_secret_or_nothing(self):
        field = SecretField(required=False)
        field.validate(Secret("s3cr3t"))
        field.validate(None)
        self.assertRaises(WrongType, field.validate, "s3cr3t")

    def test_required_field_refuses_no_secret(self):
        self.assertRaises(RequiredMissing, SecretField().validate, None)

    def test_field_has_no_default_value(self):
        self.assertRaises(ValueError, SecretField, default=Secret("s3cr3t"))

    def test_from_unicode(self):
        field = SecretField(required=False)
        self.assertEqual(field.fromUnicode("s3cr3t"), Secret("s3cr3t"))
        self.assertIsNone(field.fromUnicode(""))


class TestSecretRecord(unittest.TestCase):

    layer = IMIO_SECRETFIELD_INTEGRATION_TESTING

    def setUp(self):
        self.registry = getUtility(IRegistry)
        self.prefix = ISecretSettings.__identifier__

    def test_record_field_is_a_persistent_copy_of_the_schema_field(self):
        field = self.registry.records[f"{self.prefix}.api_key"].field
        self.assertIsInstance(field, PersistentSecretField)
        self.assertIsNot(field, ISecretSettings["api_key"])
        self.assertEqual(field.hint_length, 4)
        self.assertEqual(ISecretSettings["api_key"].__name__, "api_key")

    def test_record_starts_with_no_secret(self):
        self.assertIsNone(self.registry[f"{self.prefix}.password"])

    def test_record_holds_a_secret(self):
        name = f"{self.prefix}.password"
        api.portal.set_registry_record(name, Secret("s3cr3t"))
        self.assertEqual(api.portal.get_registry_record(name).reveal(), "s3cr3t")
        proxy = self.registry.forInterface(ISecretSettings)
        self.assertEqual(proxy.password, Secret("s3cr3t"))
        proxy.password = None
        self.assertIsNone(self.registry[name])

    def test_record_refuses_a_plain_text(self):
        with self.assertRaises(WrongType) as raised:
            self.registry[f"{self.prefix}.password"] = "s3cr3t"
        error = raised.exception
        self.assertNotIn("s3cr3t", str(error) + repr(error) + repr(error.value))
