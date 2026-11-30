from app.infrastructure.otp.service import generate_otp_code, hash_otp, verify_otp


def test_generate_otp_length():
    code = generate_otp_code()
    assert code.isdigit()
    assert len(code) == 6


def test_otp_hash_roundtrip():
    code = "123456"
    digest = hash_otp(code)
    assert verify_otp(code, digest)
    assert not verify_otp("000000", digest)
