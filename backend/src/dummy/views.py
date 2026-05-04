from fastapi import APIRouter
from fastapi.param_functions import Depends

from src.auth.dependencies import get_current_user_payload
from src.common.pagination import Pagination, get_pagination
from src.dummy.dependencies import get_dummy_service
from src.dummy.entities import DummyEntity
from src.dummy.schemas import DummyModelDTO, DummyModelInputDTO
from src.dummy.services import DummyService
from src.users.schemas import UserPayload

router = APIRouter()


@router.get("/", response_model=list[DummyModelDTO])
async def get_dummy_models(
    pagination: Pagination = Depends(get_pagination),
    dummy_service: DummyService = Depends(get_dummy_service),
    user_payload: UserPayload = Depends(get_current_user_payload),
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


@router.post("/")
async def create_dummy_model(
    new_dummy_object: DummyModelInputDTO,
    dummy_service: DummyService = Depends(get_dummy_service),
    user_payload: UserPayload = Depends(get_current_user_payload),
) -> None:
    """
    Creates dummy model in the database.

    :param new_dummy_object: new dummy model item.
    :param dummy_service: application service for dummy models.
    """
    await dummy_service.create_dummy(name=new_dummy_object.name)
