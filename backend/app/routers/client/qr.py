from fastapi import APIRouter, Depends

from app.core.deps import require_role
from app.core.security import create_checkin_token
from app.models.user import Role, User
from app.schemas.attendance import ClientQrCode

router = APIRouter(prefix="/client", tags=["client"])


@router.get("/qr", response_model=ClientQrCode)
def my_qr_code(user: User = Depends(require_role(Role.client))):
    import qrcode
    import qrcode.image.svg

    token, expires_at = create_checkin_token(user.id)
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=4, box_size=8)
    qr.add_data(token)
    qr.make(fit=True)
    image = qr.make_image(
        image_factory=qrcode.image.svg.SvgPathImage,
        fill_color="#101613",
        back_color="#ffffff",
    )
    svg = image.to_string()
    if isinstance(svg, bytes):
        svg = svg.decode("utf-8")
    return ClientQrCode(token=token, expires_at=expires_at, svg=svg)
