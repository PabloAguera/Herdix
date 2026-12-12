from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_ganaderia_usuario, require_editor
from app.db.database import get_db
from app.models.ganaderia import GanaderiaUsuario
from app.models.animal import Animal
from app.models.compra import CompraAnio
from app.schemas.compra import CompraCreate, CompraRead

router = APIRouter(prefix="/ganaderias/{ganaderia_id}/compras", tags=["compras"])


@router.get("/", response_model=list[CompraRead])
def listar_compras(
    ganaderia_id: int,
    anio: int | None = None,
    gu: GanaderiaUsuario = Depends(get_ganaderia_usuario),
    db: Session = Depends(get_db),
):
    query = db.query(CompraAnio).filter_by(ganaderia_id=ganaderia_id)
    if anio:
        query = query.filter_by(anio=anio)
    return query.order_by(CompraAnio.fecha_exacta.desc()).all()


@router.post("/", response_model=CompraRead, status_code=status.HTTP_201_CREATED)
def registrar_compra(
    ganaderia_id: int,
    body: CompraCreate,
    gu: GanaderiaUsuario = Depends(require_editor),
    db: Session = Depends(get_db),
):
    if body.ganaderia_id != ganaderia_id:
        raise HTTPException(status_code=400, detail="ganaderia_id no coincide con la URL")

    compra = CompraAnio(**body.model_dump())
    db.add(compra)
    db.commit()
    db.refresh(compra)
    return compra


@router.delete("/{compra_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_compra(
    ganaderia_id: int,
    compra_id: int,
    eliminar_animal: bool = True,
    gu: GanaderiaUsuario = Depends(require_editor),
    db: Session = Depends(get_db),
):
    """
    Deshace una compra registrada por error: borra el registro y también el animal del
    censo, porque nunca llegó a entrar (si ya salió de la ganadería, su historial no se
    toca). Con ?eliminar_animal=false solo se borra el registro de la compra.
    """
    compra = db.query(CompraAnio).filter_by(id=compra_id, ganaderia_id=ganaderia_id).first()
    if not compra:
        raise HTTPException(status_code=404, detail="Compra no encontrada")
    # El animal del censo solo viene de esta compra si es la última de ese crotal: si se
    # vendió y se volvió a comprar, borrar la compra antigua no lo saca del censo.
    hay_otra_posterior = db.query(CompraAnio.id).filter(
        CompraAnio.ganaderia_id == ganaderia_id,
        CompraAnio.crotal_animal == compra.crotal_animal,
        CompraAnio.id > compra.id,
    ).first() is not None
    if eliminar_animal and not hay_otra_posterior:
        db.query(Animal).filter_by(crotal=compra.crotal_animal, ganaderia_id=ganaderia_id).delete()
    db.delete(compra)
    db.commit()
