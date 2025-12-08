from .base import Base
from .reading_base import ReadingBase


class Incident(Base, ReadingBase):
    __tablename__ = "incidents"
