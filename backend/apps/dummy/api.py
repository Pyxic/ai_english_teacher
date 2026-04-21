from fastapi import APIRouter
from fastapi.param_functions import Depends

from backend.apps.dummy.dependencies import get_dummy_service
from backend.apps.dummy.entities import DummyEntity
from backend.apps.dummy.schemas import DummyModelDTO, DummyModelInputDTO
from backend.apps.dummy.service import DummyService
from backend.presentation.api.utils import Pagination, get_pagination

router = APIRouter()


@router.get("/", response_model=list[DummyModelDTO])
async def get_dummy_models(
    pagination: Pagination = Depends(get_pagination),
    dummy_service: DummyService = Depends(get_dummy_service),
) -> list[DummyEntity]:
    """
    Retrieve all dummy objects from the database.

    :param pagination: pagination params.
    :param dummy_service: application service for dummy models.
    :return: list of dummy objects from database.
    """
    return list(
        await dummy_service.list_dummies(
            limit=pagination.limit,
            offset=pagination.offset,
        ),
    )


@router.put("/")
async def create_dummy_model(
    new_dummy_object: DummyModelInputDTO,
    dummy_service: DummyService = Depends(get_dummy_service),
) -> None:
    """
    Creates dummy model in the database.

    :param new_dummy_object: new dummy model item.
    :param dummy_service: application service for dummy models.
    """
    await dummy_service.create_dummy(name=new_dummy_object.name)
