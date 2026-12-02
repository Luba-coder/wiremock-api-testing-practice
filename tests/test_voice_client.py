import pytest
import requests


BASE_URL = "http://localhost:8080"


@pytest.fixture(autouse=True)
def reset_wiremock():
    """Подготавливаем WireMock перед каждым тестом."""

    # Очищаем историю запросов
    journal_response = requests.delete(
        f"{BASE_URL}/__admin/requests"
    )

    assert journal_response.status_code == 200

    # Сбрасываем состояния сценариев
    scenario_response = requests.post(
        f"{BASE_URL}/__admin/scenarios/reset"
    )

    assert scenario_response.status_code == 200


def test_cannot_get_result_before_processing():
    """Нельзя получить результат до начала обработки."""

    response = requests.get(
        f"{BASE_URL}/api/voice/complaints/5001",
        timeout=5
    )

    assert response.status_code == 409
    assert response.json()["error"] == "PROCESSING_NOT_STARTED"
    assert response.json()["message"] == "Complaint processing has not started yet"


def test_complaint_is_accepted():
    """Обращение принимается в обработку."""

    response = requests.post(
        f"{BASE_URL}/api/voice/complaints",
        json={
            "text": "I cannot receive my order",
            "source": "voice"
        },
        timeout=5
    )

    assert response.status_code == 202
    assert response.json()["status"] == "processing"


def test_processing_result_is_available():

    post_response = requests.post(
        f"{BASE_URL}/api/voice/complaints",
        json={
            "text": "I cannot receive my order",
            "source": "voice"
        },
        timeout=5
    )

    assert post_response.status_code == 202
    assert post_response.json()["status"] == "processing"

    get_response = requests.get(
        f"{BASE_URL}/api/voice/complaints/5001",
        timeout=5
    )

    assert get_response.status_code == 200
    assert get_response.json()["status"] == "completed"
    assert get_response.json()["ticket_id"] == 9001

def test_complaint_sent_only_once():
    # Отправляем одно обращение
    response = requests.post(
        f"{BASE_URL}/api/voice/complaints",
        json={
            "text": "I cannot receive my order",
            "source": "voice"
        },
        timeout=5
    )

    assert response.status_code == 202

    # Считаем количество POST-запросов
    count_response = requests.post(
        f"{BASE_URL}/__admin/requests/count",
        json={
            "method": "POST",
            "url": "/api/voice/complaints"
        },
        timeout=5
    )

    assert count_response.status_code == 200
    assert count_response.json()["count"] == 1

def test_ticket_service_returns_500():

    response = requests.post(
        f"{BASE_URL}/api/tickets/error",
        json={
            "subject": "Cannot receive order"
        },
        timeout=5
    )

    assert response.status_code == 500
    assert response.json()["error"] == "INTERNAL_SERVER_ERROR"
    assert response.json()["message"] == "Ticket service is unavailable"


def test_ticket_service_returns_400():

    response = requests.post(
        f"{BASE_URL}/api/tickets/invalid",
        json={
            "description": "Cannot receive order"
        },
        timeout=5
    )

    assert response.status_code == 400
    assert response.json()["error"] == "VALIDATION_ERROR"
    assert response.json()["message"] == "Required field subject is missing"

def test_voice_processing_timeout():

    with pytest.raises(requests.exceptions.Timeout):
        requests.get(
            f"{BASE_URL}/api/voice/slow",
            timeout=2
        )

def test_voice_processing_connection_reset():

    with pytest.raises(requests.exceptions.ConnectionError):
        requests.get(
            f"{BASE_URL}/api/voice/connection-reset",
            timeout=5
        )