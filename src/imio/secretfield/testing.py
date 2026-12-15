"""Test layers, with a content type and registry records that hold secrets."""

from imio.secretfield import SecretField
from plone.app.testing import FunctionalTesting
from plone.app.testing import IntegrationTesting
from plone.app.testing import PLONE_FIXTURE
from plone.app.testing import PloneSandboxLayer
from plone.dexterity.fti import DexterityFTI
from plone.registry.interfaces import IRegistry
from plone.supermodel import model
from plone.testing import zope
from zope.component import getUtility
from zope.interface import Interface

import imio.secretfield


class ISecretDoc(model.Schema):
    """Schema of the SecretDoc content type."""

    password = SecretField(title="Password", required=False)
    api_key = SecretField(title="API key", required=False, hint_length=4)
    shared_key = SecretField(title="Shared key", required=False, rest_api=True)


class IRequiredSecretDoc(model.Schema):
    """Schema of the RequiredSecretDoc content type."""

    token = SecretField(title="Token", required=True)


class ISecretSettings(Interface):
    """Schema of the registry records."""

    password = SecretField(title="Password", required=False)
    api_key = SecretField(title="API key", required=False, hint_length=4)
    shared_key = SecretField(title="Shared key", required=False, rest_api=True)
    token = SecretField(title="Token", required=True)


class ImioSecretfieldLayer(PloneSandboxLayer):

    defaultBases = (PLONE_FIXTURE,)

    def setUpZope(self, app, configurationContext):
        import plone.app.dexterity
        import plone.restapi

        self.loadZCML(package=plone.app.dexterity)
        self.loadZCML(package=plone.restapi)
        self.loadZCML(package=imio.secretfield)

    def setUpPloneSite(self, portal):
        for name, schema in (
            ("SecretDoc", ISecretDoc),
            ("RequiredSecretDoc", IRequiredSecretDoc),
        ):
            fti = DexterityFTI(
                name,
                title=name,
                schema=schema.__identifier__,
                klass="plone.dexterity.content.Item",
                behaviors=("plone.basic",),
                global_allow=True,
            )
            portal.portal_types._setObject(name, fti)
        getUtility(IRegistry).registerInterface(ISecretSettings)


IMIO_SECRETFIELD_FIXTURE = ImioSecretfieldLayer()


IMIO_SECRETFIELD_INTEGRATION_TESTING = IntegrationTesting(
    bases=(IMIO_SECRETFIELD_FIXTURE,),
    name="ImioSecretfieldLayer:IntegrationTesting",
)


IMIO_SECRETFIELD_FUNCTIONAL_TESTING = FunctionalTesting(
    bases=(IMIO_SECRETFIELD_FIXTURE,),
    name="ImioSecretfieldLayer:FunctionalTesting",
)


IMIO_SECRETFIELD_RESTAPI_TESTING = FunctionalTesting(
    bases=(IMIO_SECRETFIELD_FIXTURE, zope.WSGI_SERVER_FIXTURE),
    name="ImioSecretfieldLayer:RestapiTesting",
)
