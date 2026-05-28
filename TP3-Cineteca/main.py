from typing import Annotated, Optional
from fastapi import FastAPI, Body, Path, Query, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Cineteca de Películas Viejas")



# pydantic

class PeliculaBase(BaseModel):
    nombre: Annotated[str, Field(min_length=1, max_length=100, description="Nombre de la película")]
    director: Annotated[str, Field(min_length=3, max_length=80, description="Nombre del director")]
    año: Annotated[int, Field(ge=1895, le=2100, description="Año de estreno (no anterior a 1895)")]
    categoria: Annotated[str, Field(min_length=3, max_length=20, description="Categoría o género")]
    activo: Annotated[bool, Field(default=True, description="Si la película está activa en el catálogo")]


class PeliculaCreate(PeliculaBase):
    pass


class PeliculaUpdate(BaseModel):
    nombre: Annotated[Optional[str], Field(default=None, min_length=1, max_length=100)]
    director: Annotated[Optional[str], Field(default=None, min_length=3, max_length=80)]
    año: Annotated[Optional[int], Field(default=None, ge=1895, le=2100)]
    categoria: Annotated[Optional[str], Field(default=None, min_length=3, max_length=20)]
    activo: Annotated[Optional[bool], Field(default=None)]


class Pelicula(PeliculaBase):
    id: Annotated[int, Field(gt=0, description="ID único de la película")]

    model_config = {"from_attributes": True}


class MensajeRespuesta(BaseModel):
    mensaje: str
    data: Optional[Pelicula] = None


# datos

peliculas: list[dict] = [
    {"id": 1, "nombre": "Blue Velvet", "director": "David Lynch", "año": 1986, "categoria": "Crimen", "activo": True},
    {"id": 2, "nombre": "Rear Window", "director": "Alfred Hitchcock", "año": 1954, "categoria": "Suspenso", "activo": True},
    {"id": 3, "nombre": "Psycho", "director": "Alfred Hitchcock", "año": 1960, "categoria": "Terror", "activo": False},
    {"id": 4, "nombre": "Napoleon Dynamite", "director": "Jared Hess", "año": 2004, "categoria": "Comedia", "activo": True},
    {"id": 5, "nombre": "Star Wars", "director": "George Lucas", "año": 1977, "categoria": "Ficcion", "activo": False},
    {"id": 6, "nombre": "Life Of Brian", "director": "Terry Jones", "año": 1979, "categoria": "Comedia", "activo": True},
]


def _get_next_id() -> int:
    return max((p["id"] for p in peliculas), default=0) + 1


def _find_pelicula(id: int) -> dict:
    for p in peliculas:
        if p["id"] == id:
            return p
    return None



# - PATH OPERATIONS - 

@app.get(
    "/peliculas",
    response_model=list[Pelicula],
    summary="Listar películas",
    description="Devuelve todas las películas. Opcionalmente filtra por categoría.",
)
async def get_peliculas(
    categoria: Annotated[
        Optional[str],
        Query(min_length=3, max_length=20, description="Filtrar películas por categoría"),
    ] = None,
):
    if categoria:
     return [p for p in peliculas if p["categoria"].lower() == categoria.lower()]
    return peliculas


@app.get(
    "/peliculas/{id}",
    response_model=Pelicula,
    responses={404: {"description": "Película no encontrada"}},
    summary="Obtener película por ID",
)
async def get_pelicula_by_id(
    id: Annotated[int, Path(gt=0, description="ID entero mayor a 0")],
):
    pelicula = _find_pelicula(id)
    if not pelicula:
        raise HTTPException(status_code=404, detail="Película no encontrada")
    return pelicula

@app.post(
    "/peliculas",
    response_model=MensajeRespuesta,
    status_code=201,
    summary="Crear película",
)
async def crear_pelicula(
    nueva_peli: Annotated[PeliculaCreate, Body(description="Datos de la nueva película")],
):
    nuevo_id = _get_next_id()
    pelicula_dict = {"id": nuevo_id, **nueva_peli.model_dump()}
    peliculas.append(pelicula_dict)
    return MensajeRespuesta(mensaje="Película agregada con éxito", data=pelicula_dict)

@app.put(
    "/peliculas/{id}",
    response_model=MensajeRespuesta,
    responses={404: {"description": "Película no encontrada"}},
    summary="Actualizar película",
)

async def actualizar_pelicula(
    id: Annotated[int, Path(gt=0, description="ID entero mayor a 0")],
    datos_actualizados: Annotated[PeliculaUpdate, Body(description="Campos a actualizar (todos opcionales)")],
):
    pelicula = _find_pelicula(id)
    if not pelicula:
        raise HTTPException(status_code=404, detail="No se encontró la película para actualizar")

    cambios = datos_actualizados.model_dump(exclude_none=True)
    pelicula.update(cambios)
    return MensajeRespuesta(mensaje="Película actualizada", data=pelicula)


@app.delete(
    "/peliculas/{id}",
    response_model=MensajeRespuesta,
    responses={404: {"description": "ID no encontrado"}},
    summary="Eliminar película",
)
async def eliminar_pelicula(
    id: Annotated[int, Path(gt=0, description="ID entero mayor a 0")],
):
    for i, p in enumerate(peliculas):
        if p["id"] == id:
            eliminada = peliculas.pop(i)
            return MensajeRespuesta(
            mensaje=f"Película '{eliminada['nombre']}' eliminada",
            data=eliminada,
            )
    raise HTTPException(status_code=404, detail="ID no encontrado")