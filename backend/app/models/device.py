
from sqlalchemy import String, Text, DateTime
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.database import Base


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=True
    )

    device_no: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        comment="设备编号"
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="设备名称"
    )

    category: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="设备类别"
    )

    brand: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="设备品牌"
    )

    model: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="设备型号"
    )

    location: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="设备位置"
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="NORMAL",
        comment="设备状态"
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="设备描述"
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[DateTime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
