from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.database import get_db
from app.models.usuario import Usuario
from app.models.ganaderia import Ganaderia, GanaderiaUsuario, RolUsuario

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    """Extrae el usuario autenticado a partir del JWT."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciales inválidas",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception

    user_id: str | None = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    usuario = db.get(Usuario, int(user_id))
    if usuario is None:
        raise credentials_exception

    # Tokens emitidos antes de un cambio de contraseña dejan de ser válidos.
    # Los tokens antiguos (sin "ver") equivalen a la versión 0.
    if payload.get("ver", 0) != usuario.token_version:
        raise credentials_exception

    return usuario


def get_ganaderia_usuario(
    ganaderia_id: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GanaderiaUsuario:
    """
    Verifica que el usuario pertenece a la ganadería. Una ganadería en la papelera no
    existe para nadie (ni para su admin): solo se puede restaurar (ver routers/ganaderias).
    """
    gu = (
        db.query(GanaderiaUsuario)
        .join(Ganaderia, Ganaderia.id == GanaderiaUsuario.ganaderia_id)
        .filter(
            GanaderiaUsuario.ganaderia_id == ganaderia_id,
            GanaderiaUsuario.usuario_id == current_user.id,
            Ganaderia.eliminada_en.is_(None),
        )
        .first()
    )
    if not gu:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes acceso a esta ganadería",
        )
    return gu


def require_editor(
    gu: GanaderiaUsuario = Depends(get_ganaderia_usuario),
) -> GanaderiaUsuario:
    """
    Verifica que el usuario puede registrar y modificar datos (admin o colaborador).
    Todo endpoint que escriba datos de la ganadería debe usarla.
    """
    if gu.rol not in (RolUsuario.admin, RolUsuario.colaborador):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tu acceso a esta ganadería es de solo lectura",
        )
    return gu


def require_admin(
    gu: GanaderiaUsuario = Depends(get_ganaderia_usuario),
) -> GanaderiaUsuario:
    """Verifica que el usuario es admin de la ganadería."""
    if gu.rol != RolUsuario.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requiere rol de administrador",
        )
    return gu
