"""Biometric prompt answers on Appium Android and iOS; desktop sessions refuse with E0105."""

import pytest
from selenium.common.exceptions import InvalidSessionIdException, WebDriverException

from optics_framework.common.error import Code, OpticsError
from tests.units.fake_appium import AppiumServer, started_driver

pytestmark = pytest.mark.white_box

ANDROID = {
    "platformName": "Android",
    "appium:automationName": "UiAutomator2",
    "appium:appPackage": "in.app",
    "appium:appActivity": ".Main",
}
IOS = {"platformName": "iOS", "appium:automationName": "XCUITest", "appium:bundleId": "in.app"}
MAC = {
    "platformName": "Mac",
    "appium:automationName": "Mac2",
    "appium:bundleId": "com.apple.TextEdit",
    "appium:appName": "TextEdit",
}
SCRIPTS = ("mobile: fingerprint", "mobile: enrollBiometric", "mobile: sendBiometricMatch")


def test_android_matching_print_uses_the_enrolled_id(monkeypatch):
    server = AppiumServer()
    driver = started_driver(monkeypatch, server, ANDROID)

    driver.send_biometric(True, "fingerprint")

    assert server.commands(*SCRIPTS) == [("mobile: fingerprint", {"fingerprintId": 1})]


def test_android_failing_print_uses_an_unknown_id(monkeypatch):
    server = AppiumServer()
    driver = started_driver(monkeypatch, server, ANDROID)

    driver.send_biometric(False, "fingerprint")

    assert server.commands(*SCRIPTS) == [("mobile: fingerprint", {"fingerprintId": 10})]


def test_android_emulator_has_no_face_prompt(monkeypatch):
    server = AppiumServer()
    driver = started_driver(monkeypatch, server, ANDROID)

    with pytest.raises(OpticsError) as caught:
        driver.send_biometric(True, "face")

    assert caught.value.code == Code.E0105
    assert server.commands(*SCRIPTS) == []


@pytest.mark.parametrize(
    ("matches", "kind", "sensor"),
    [(True, "fingerprint", "touchId"), (False, "fingerprint", "touchId"), (True, "face", "faceId"), (False, "face", "faceId")],
)
def test_ios_enrolls_then_sends_the_match(monkeypatch, matches, kind, sensor):
    server = AppiumServer()
    driver = started_driver(monkeypatch, server, IOS)

    driver.send_biometric(matches, kind)

    assert server.commands(*SCRIPTS) == [
        ("mobile: enrollBiometric", {"isEnabled": True}),
        ("mobile: sendBiometricMatch", {"type": sensor, "match": matches}),
    ]


def test_desktop_session_refuses_the_biometric_keyword(monkeypatch):
    server = AppiumServer()
    driver = started_driver(monkeypatch, server, MAC)

    with pytest.raises(OpticsError) as caught:
        driver.send_biometric(True, "fingerprint")

    assert caught.value.code == Code.E0105
    assert not driver.supports("send_biometric")
    assert server.commands(*SCRIPTS) == []


def test_driver_errors_become_e0401(monkeypatch):
    server = AppiumServer({"mobile: fingerprint": WebDriverException("not an emulator")})
    driver = started_driver(monkeypatch, server, ANDROID)

    with pytest.raises(OpticsError) as caught:
        driver.send_biometric(True, "fingerprint")

    assert caught.value.code == Code.E0401
    assert "Could not answer the biometric prompt" in str(caught.value)


def test_a_dead_appium_session_surfaces_as_e0106(monkeypatch):
    server = AppiumServer({"mobile: fingerprint": InvalidSessionIdException("A session is either terminated or not started")})
    driver = started_driver(monkeypatch, server, ANDROID)

    with pytest.raises(OpticsError) as caught:
        driver.send_biometric(True, "fingerprint")

    assert caught.value.code == Code.E0106
