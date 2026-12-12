"""Send Biometric through the Optics facade on the fake phone: arguments, validation, unsupported drivers."""

import pytest

from optics_framework.common.driver_interface import DriverInterface
from optics_framework.common.error import Code, OpticsError
from optics_framework.optics import Optics
from tests.units.fakes import Node, Phone, optics_over, phone_keywords

pytestmark = pytest.mark.white_box


@pytest.fixture
def optics(tmp_path, fake_time):
    phone = Phone([Node("Home", (10, 10))])
    return phone, optics_over(action_keyword=phone_keywords(phone, tmp_path).action_keyword)


def test_defaults_pass_a_fingerprint_prompt(optics):
    phone, facade = optics

    facade.send_biometric()

    assert phone.biometrics == [(True, "fingerprint")]


def test_fail_and_face_reach_the_driver_whatever_the_case(optics):
    phone, facade = optics

    facade.send_biometric(result=" FAIL ", kind="Face")

    assert phone.biometrics == [(False, "face")]


@pytest.mark.parametrize(("result", "kind"), [("maybe", "face"), ("match", "iris")])
def test_a_wrong_value_is_e0403_and_sends_nothing(optics, result, kind):
    phone, facade = optics

    with pytest.raises(OpticsError) as caught:
        facade.send_biometric(result=result, kind=kind)

    assert caught.value.code == Code.E0403
    assert phone.biometrics == []


def test_a_driver_without_it_raises_e0105():
    class _Bare(DriverInterface):
        pass

    _Bare.__abstractmethods__ = frozenset()
    facade = Optics()
    facade.setup(config={
        "driver_sources": [{"appium": {"enabled": True, "capabilities": {"platformName": "Android"}}}],
        "elements_sources": [],
    })
    try:
        facade.action_keyword.driver = _Bare()
        with pytest.raises(OpticsError) as caught:
            facade.send_biometric()
        assert caught.value.code == Code.E0105
    finally:
        facade.quit()
