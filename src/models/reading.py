from .base import Base
from .reading_base import ReadingBase


class Reading(Base, ReadingBase):
    __tablename__ = "readings"
