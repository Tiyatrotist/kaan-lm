"""Google Play çevirisi: subscriptionsv2 cevabı ve RTDN gövdesi."""
# shortcut: ağ doğrulaması yok; Play servis hesabı (veli hesabı + hukuki adımlar) gelince eklenecek
import base64
import json

from .abonelik import zaman_coz

DURUMLAR = {
    "SUBSCRIPTION_STATE_ACTIVE": "aktif",
    "SUBSCRIPTION_STATE_IN_GRACE_PERIOD": "odeme_sorunu",
    "SUBSCRIPTION_STATE_ON_HOLD": "askida",
    "SUBSCRIPTION_STATE_PAUSED": "duraklatildi",
    "SUBSCRIPTION_STATE_CANCELED": "iptal",
    "SUBSCRIPTION_STATE_EXPIRED": "bitti",
    "SUBSCRIPTION_STATE_PENDING": "beklemede",
}


def durum_cevir(v2: dict) -> tuple:
    """subscriptionsv2.get cevabı -> (durum, bitis ISO UTC | None, onaylandi)."""
    durum = DURUMLAR.get(v2.get("subscriptionState"), "beklemede")
    zamanlar = [zaman_coz(k["expiryTime"]) for k in v2.get("lineItems", []) if k.get("expiryTime")]
    bitis = max(zamanlar).isoformat() if zamanlar else None
    onaylandi = v2.get("acknowledgementState") == "ACKNOWLEDGEMENT_STATE_ACKNOWLEDGED"
    return durum, bitis, onaylandi


def rtdn_coz(pubsub_govde: dict):
    """Pub/Sub push gövdesi -> abonelik bildirimi alanları; test bildirimi/başka tür -> None."""
    veri = json.loads(base64.b64decode(pubsub_govde["message"]["data"]))
    bildirim = veri.get("subscriptionNotification")
    if not bildirim:
        return None
    # subscriptionId güncel belgede yok (eski bildirimlerde olabilir); yoksa None.
    return {
        "purchaseToken": bildirim.get("purchaseToken"),
        "subscriptionId": bildirim.get("subscriptionId"),
        "notificationType": bildirim.get("notificationType"),
    }
