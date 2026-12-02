"""Extensible payment gateway abstractions (Sandbox Card + COD, ready for Stripe)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
import re
from typing import Optional
import uuid

from django.utils import timezone

from apps.orders.models import Order, Payment


class PaymentGatewayError(Exception):
    """Raised when payment validation or processing fails."""


@dataclass(frozen=True)
class PaymentResult:
    status: str
    provider: str
    transaction_id: str
    card_brand: str = ""
    card_last4: str = ""
    failure_reason: str = ""
    paid_at: Optional[datetime] = None


class PaymentGateway(ABC):
    """Base interface so external providers (e.g. Stripe) plug in without checkout rewrites."""

    method: str
    provider: str

    @abstractmethod
    def process(self, order: Order, payload: dict) -> PaymentResult:
        """Execute or initialize payment for ``order`` and return a ``PaymentResult``."""


class SandboxCardPaymentGateway(PaymentGateway):
    """Local offline simulated card gateway using masked test metadata only."""

    method = Payment.Method.CARD
    provider = "sandbox"

    def process(self, order: Order, payload: dict) -> PaymentResult:
        # Reject raw PAN or CVV fields explicitly so sensitive data is never processed/stored
        if any(k in payload for k in ("cardNumber", "card_number", "cvv", "cvc", "pan")):
            raise PaymentGatewayError(
                "Raw card numbers and CVV must not be submitted. Send masked sandbox metadata only."
            )

        last4 = str(payload.get("cardLast4") or "4242").strip()
        if not re.fullmatch(r"\d{4}", last4):
            raise PaymentGatewayError("Invalid sandbox card last 4 digits.")

        card_brand = str(payload.get("cardBrand") or "Sandbox Visa").strip()[:32]
        simulate_outcome = str(payload.get("simulateOutcome") or "succeed").strip().lower()

        txn_id = f"SBX-{uuid.uuid4().hex[:12].upper()}"
        if simulate_outcome == "fail":
            return PaymentResult(
                status=Payment.Status.FAILED,
                provider=self.provider,
                transaction_id=txn_id,
                card_brand=card_brand,
                card_last4=last4,
                failure_reason="Simulated sandbox card decline.",
                paid_at=None,
            )

        return PaymentResult(
            status=Payment.Status.SUCCEEDED,
            provider=self.provider,
            transaction_id=txn_id,
            card_brand=card_brand,
            card_last4=last4,
            paid_at=timezone.now(),
        )


class CashOnDeliveryGateway(PaymentGateway):
    """Cash on Delivery gateway creating a pending payment settled upon delivery."""

    method = Payment.Method.CASH_ON_DELIVERY
    provider = "cod"

    def process(self, order: Order, payload: dict) -> PaymentResult:
        return PaymentResult(
            status=Payment.Status.PENDING,
            provider=self.provider,
            transaction_id=f"COD-{uuid.uuid4().hex[:12].upper()}",
            paid_at=None,
        )


PAYMENT_GATEWAYS: dict[str, PaymentGateway] = {
    Payment.Method.CARD: SandboxCardPaymentGateway(),
    Payment.Method.CASH_ON_DELIVERY: CashOnDeliveryGateway(),
}


def get_payment_gateway(payment_method: str) -> PaymentGateway:
    gateway = PAYMENT_GATEWAYS.get(payment_method)
    if gateway is None:
        raise PaymentGatewayError(f"Unsupported payment method '{payment_method}'.")
    return gateway
