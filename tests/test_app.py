from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

import src.app as app_module


ACTIVITY_NAME = "Test Activity"
EXISTING_EMAIL = "member@example.com"


@pytest.fixture(autouse=True)
def isolate_activity_state():
    original_activities = deepcopy(app_module.activities)
    app_module.activities.clear()
    app_module.activities.update(
        {
            ACTIVITY_NAME: {
                "description": "Activity for API tests",
                "schedule": "Mondays",
                "max_participants": 10,
                "participants": [EXISTING_EMAIL],
            }
        }
    )

    yield

    app_module.activities.clear()
    app_module.activities.update(original_activities)


@pytest.fixture
def client():
    with TestClient(app_module.app) as test_client:
        yield test_client


def test_get_activities_returns_participants(client):
    # Arrange
    expected_participants = [EXISTING_EMAIL]

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json()[ACTIVITY_NAME]["participants"] == expected_participants


def test_signup_adds_participant(client):
    # Arrange
    email = "new-member@example.com"

    # Act
    response = client.post(
        f"/activities/{ACTIVITY_NAME}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for {ACTIVITY_NAME}"}
    assert email in app_module.activities[ACTIVITY_NAME]["participants"]


def test_signup_rejects_unknown_activity(client):
    # Arrange
    activity_name = "Unknown Activity"
    email = "new-member@example.com"

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_signup_rejects_duplicate_participant(client):
    # Arrange
    email = EXISTING_EMAIL

    # Act
    response = client.post(
        f"/activities/{ACTIVITY_NAME}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"


def test_unregister_removes_all_matching_participant_entries(client):
    # Arrange
    duplicate_email = "duplicate@example.com"
    app_module.activities[ACTIVITY_NAME]["participants"].extend(
        [duplicate_email, duplicate_email]
    )

    # Act
    response = client.delete(
        f"/activities/{ACTIVITY_NAME}/signup",
        params={"email": duplicate_email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "message": f"Unregistered {duplicate_email} from {ACTIVITY_NAME}"
    }
    assert duplicate_email not in app_module.activities[ACTIVITY_NAME]["participants"]


def test_unregister_rejects_unknown_activity(client):
    # Arrange
    activity_name = "Unknown Activity"
    email = EXISTING_EMAIL

    # Act
    response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_rejects_unregistered_participant(client):
    # Arrange
    email = "not-registered@example.com"

    # Act
    response = client.delete(
        f"/activities/{ACTIVITY_NAME}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"
