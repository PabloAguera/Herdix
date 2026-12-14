from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_ganaderia_usuario, require_editor
from app.db.database import get_db
from app.models.animal_historial import AnimalHistorial
from app.models.ganaderia import GanaderiaUsuario
from app.models.venta import DestinoVenta, VentaAnio
from app.services.ventas import ventas_vigentes
from app.schemas.venta import LiquidacionRequest, VentaRead

router = APIRouter(prefix="/ganaderias/{ganaderia_id}/ventas", tags=["ventas"])


@router.get("/", response_model=list[VentaRead])
def listar_ventas(
    ganaderia_id: int,
    anio: int | None = None,
    gu: GanaderiaUsuario = Depends(get_ganaderia_usuario),
    db: Session = Depends(get_db),
):
    query = ventas_vigentes(db, ganaderia_id)
    if anio:
        query = query.filter(VentaAnio.anio == anio)
    return query.order_by(VentaAnio.fecha_exacta.desc()).all()


@router.put("/{venta_id}/liquidacion", response_model=VentaRead)
def liquidar_venta(
    ganaderia_id: int,
    venta_id: int,
    body: LiquidacionRequest,
    gu: GanaderiaUsuario = Depends(require_editor),
    db: Session = Depends(get_db),
):
    """
    Completa (o corrige) el importe de una venta a carne con la liquidación del matadero:
    kg de canal × €/kg, o el total directamente. La venta sigue contando en el año de la
    salida del animal, aunque se liquide después.
    """
    venta = ventas_vigentes(db, ganaderia_id).filter(VentaAnio.id == venta_id).first()
    if not venta:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    if venta.destino != DestinoVenta.carne:
        raise HTTPException(status_code=400, detail="Solo se liquidan las ventas a carne")

    por_kg = body.peso_canal_kg is not None
    venta.peso_canal_kg = body.peso_canal_kg if por_kg else None
    venta.precio_kg = body.precio_kg if por_kg else None
    venta.precio = body.importe()
    venta.fecha_liquidacion = body.fecha_liquidacion
    # La baja guarda también el importe: de ahí salen los totales y el balance
    baja = db.get(AnimalHistorial, venta.historial_id)
    baja.precio = venta.precio
    db.commit()
    db.refresh(venta)
    return venta


@router.delete("/{venta_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_venta(
    ganaderia_id: int,
    venta_id: int,
    gu: GanaderiaUsuario = Depends(require_editor),
    db: Session = Depends(get_db),
):
    """Elimina un registro de venta (no restaura el animal al censo)."""
    venta = db.query(VentaAnio).filter_by(id=venta_id, ganaderia_id=ganaderia_id).first()
    if not venta:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    db.delete(venta)
    db.commit()
