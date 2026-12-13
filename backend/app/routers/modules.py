from fastapi import APIRouter, Depends

from app.data_loader import DataStore, get_store
from app.schemas import ModuleOut
from app.utils import df_vers_dicts

router = APIRouter(tags=["modules"])


@router.get("/modules", response_model=list[ModuleOut])
def lister_modules(store: DataStore = Depends(get_store)) -> list[ModuleOut]:
    df = store.dim_module.sort_values(["annee", "code_presentation", "code_module"])
    return [ModuleOut(**row) for row in df_vers_dicts(df)]
