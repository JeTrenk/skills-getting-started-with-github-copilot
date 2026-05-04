"""
Tests for the Mergington High School API
"""

import pytest
from fastapi.testclient import TestClient
from src.app import app, activities


@pytest.fixture
def client():
    """Create a test client for the FastAPI app"""
    return TestClient(app)


@pytest.fixture(autouse=True)
def reset_activities():
    """Reset activities to their initial state before each test"""
    activities.clear()
    activities.update({
        "Basketball Team": {
            "description": "Play basketball and learn team strategies",
            "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
            "max_participants": 15,
            "participants": []
        },
        "Soccer Club": {
            "description": "Practice soccer skills and play matches",
            "schedule": "Wednesdays and Fridays, 3:00 PM - 4:30 PM",
            "max_participants": 20,
            "participants": []
        },
        "Chess Club": {
            "description": "Learn strategies and compete in chess tournaments",
            "schedule": "Fridays, 3:30 PM - 5:00 PM",
            "max_participants": 12,
            "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
        }
    })
    yield
    activities.clear()


class TestGetActivities:
    """Tests for the GET /activities endpoint"""

    def test_get_activities_returns_all_activities(self, client):
        """Test that GET /activities returns all activities"""
        response = client.get("/activities")
        assert response.status_code == 200
        data = response.json()
        assert "Basketball Team" in data
        assert "Soccer Club" in data
        assert "Chess Club" in data

    def test_get_activities_returns_correct_structure(self, client):
        """Test that activities have the correct structure"""
        response = client.get("/activities")
        data = response.json()
        activity = data["Basketball Team"]
        assert "description" in activity
        assert "schedule" in activity
        assert "max_participants" in activity
        assert "participants" in activity

    def test_get_activities_shows_existing_participants(self, client):
        """Test that existing participants are included"""
        response = client.get("/activities")
        data = response.json()
        chess = data["Chess Club"]
        assert "michael@mergington.edu" in chess["participants"]
        assert "daniel@mergington.edu" in chess["participants"]


class TestSignup:
    """Tests for the POST /activities/{activity_name}/signup endpoint"""

    def test_signup_successful(self, client):
        """Test successful signup for an activity"""
        response = client.post(
            "/activities/Basketball Team/signup?email=john@mergington.edu"
        )
        assert response.status_code == 200
        data = response.json()
        assert "Signed up john@mergington.edu for Basketball Team" in data["message"]

    def test_signup_adds_participant(self, client):
        """Test that signup actually adds the participant"""
        client.post(
            "/activities/Basketball Team/signup?email=john@mergington.edu"
        )
        response = client.get("/activities")
        data = response.json()
        assert "john@mergington.edu" in data["Basketball Team"]["participants"]

    def test_signup_duplicate_raises_error(self, client):
        """Test that signing up twice raises an error"""
        # First signup
        response1 = client.post(
            "/activities/Basketball Team/signup?email=john@mergington.edu"
        )
        assert response1.status_code == 200

        # Second signup (duplicate)
        response2 = client.post(
            "/activities/Basketball Team/signup?email=john@mergington.edu"
        )
        assert response2.status_code == 400
        data = response2.json()
        assert "already signed up" in data["detail"]

    def test_signup_to_nonexistent_activity(self, client):
        """Test that signing up for a non-existent activity raises an error"""
        response = client.post(
            "/activities/Nonexistent Club/signup?email=john@mergington.edu"
        )
        assert response.status_code == 404
        data = response.json()
        assert "Activity not found" in data["detail"]

    def test_signup_multiple_students_same_activity(self, client):
        """Test that multiple students can sign up for the same activity"""
        client.post(
            "/activities/Basketball Team/signup?email=john@mergington.edu"
        )
        client.post(
            "/activities/Basketball Team/signup?email=jane@mergington.edu"
        )
        
        response = client.get("/activities")
        data = response.json()
        participants = data["Basketball Team"]["participants"]
        assert "john@mergington.edu" in participants
        assert "jane@mergington.edu" in participants
        assert len(participants) == 2


class TestUnregister:
    """Tests for the POST /activities/{activity_name}/unregister endpoint"""

    def test_unregister_successful(self, client):
        """Test successful unregistration from an activity"""
        # First signup
        client.post(
            "/activities/Basketball Team/signup?email=john@mergington.edu"
        )
        
        # Then unregister
        response = client.post(
            "/activities/Basketball Team/unregister?email=john@mergington.edu"
        )
        assert response.status_code == 200
        data = response.json()
        assert "Unregistered john@mergington.edu from Basketball Team" in data["message"]

    def test_unregister_removes_participant(self, client):
        """Test that unregister actually removes the participant"""
        # Signup
        client.post(
            "/activities/Basketball Team/signup?email=john@mergington.edu"
        )
        
        # Unregister
        client.post(
            "/activities/Basketball Team/unregister?email=john@mergington.edu"
        )
        
        # Verify removal
        response = client.get("/activities")
        data = response.json()
        assert "john@mergington.edu" not in data["Basketball Team"]["participants"]

    def test_unregister_existing_participant(self, client):
        """Test unregistering a participant who was already registered"""
        response = client.post(
            "/activities/Chess Club/unregister?email=michael@mergington.edu"
        )
        assert response.status_code == 200
        
        # Verify removal
        response = client.get("/activities")
        data = response.json()
        assert "michael@mergington.edu" not in data["Chess Club"]["participants"]
        assert "daniel@mergington.edu" in data["Chess Club"]["participants"]

    def test_unregister_not_signed_up(self, client):
        """Test that unregistering someone not signed up raises an error"""
        response = client.post(
            "/activities/Basketball Team/unregister?email=unknown@mergington.edu"
        )
        assert response.status_code == 400
        data = response.json()
        assert "not signed up" in data["detail"]

    def test_unregister_from_nonexistent_activity(self, client):
        """Test that unregistering from a non-existent activity raises an error"""
        response = client.post(
            "/activities/Nonexistent Club/unregister?email=john@mergington.edu"
        )
        assert response.status_code == 404
        data = response.json()
        assert "Activity not found" in data["detail"]


class TestIntegration:
    """Integration tests for multiple operations"""

    def test_signup_and_unregister_flow(self, client):
        """Test full signup and unregister flow"""
        # Signup
        response1 = client.post(
            "/activities/Basketball Team/signup?email=john@mergington.edu"
        )
        assert response1.status_code == 200

        # Verify signup
        response2 = client.get("/activities")
        data2 = response2.json()
        assert "john@mergington.edu" in data2["Basketball Team"]["participants"]

        # Unregister
        response3 = client.post(
            "/activities/Basketball Team/unregister?email=john@mergington.edu"
        )
        assert response3.status_code == 200

        # Verify unregister
        response4 = client.get("/activities")
        data4 = response4.json()
        assert "john@mergington.edu" not in data4["Basketball Team"]["participants"]

    def test_multiple_signups_and_unregisters(self, client):
        """Test multiple signup and unregister operations"""
        emails = ["alice@mergington.edu", "bob@mergington.edu", "charlie@mergington.edu"]
        
        # Sign up all
        for email in emails:
            response = client.post(
                f"/activities/Soccer Club/signup?email={email}"
            )
            assert response.status_code == 200

        # Verify all are signed up
        response = client.get("/activities")
        data = response.json()
        for email in emails:
            assert email in data["Soccer Club"]["participants"]
        assert len(data["Soccer Club"]["participants"]) == 3

        # Unregister one
        client.post(
            "/activities/Soccer Club/unregister?email=bob@mergington.edu"
        )

        # Verify one is removed
        response = client.get("/activities")
        data = response.json()
        assert "alice@mergington.edu" in data["Soccer Club"]["participants"]
        assert "bob@mergington.edu" not in data["Soccer Club"]["participants"]
        assert "charlie@mergington.edu" in data["Soccer Club"]["participants"]
        assert len(data["Soccer Club"]["participants"]) == 2
