import hashlib
from itsdangerous import URLSafeSerializer, BadSignature

SALT = "cents-sentinel-unsubscribe-v1"


def make_token(subscriber_id, version, secret_key):
    serializer = URLSafeSerializer(secret_key, salt=SALT)
    return serializer.dumps({
        "subscriber_id": int(subscriber_id),
        "version": int(version)
    })


def hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def read_token(token, secret_key):
    serializer = URLSafeSerializer(secret_key, salt=SALT)

    try:
        payload = serializer.loads(token)
        subscriber_id = payload.get("subscriber_id")
        version = payload.get("version")

        if (
            type(subscriber_id) is not int
            or subscriber_id < 1
            or type(version) is not int
            or version < 0
        ):
            return None

        return subscriber_id, version

    except (BadSignature, TypeError, ValueError, AttributeError):
        return None
