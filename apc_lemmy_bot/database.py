#    Copyright (C) 2023-2026 Carles Muñoz Gorriz <carlesmu@internautas.org>
#
#    SPDX-License-Identifier: AGPL-3.0-or-later
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
"""apc_lemmy_bot database module."""

import datetime
import logging
import random
import urllib.request
from types import TracebackType
from typing import Self, cast
from uuid import UUID

import sqlalchemy as sa
import sqlalchemy.orm as saorm
from sqlalchemy_utils import database_exists

from apc_lemmy_bot import __version__, apc_lb_conf
from apc_lemmy_bot.event import Event

# Changing to the new UUID, returns this error (we maintain the uuid import for
# the SQLAlchemy definitions):
# > ``sqlalchemy.orm.exc.MappedAnnotationError``: Could not locate SQLAlchemy Core
# > type for Python type <class 'apc_lemmy_bot.resilient_uuid.UUID'> inside the
# > 'id_uuid' attribute Mapped annotation
from apc_lemmy_bot.resilient_uuid import UUID as R_UUID

logger = logging.getLogger(__name__)

__all__ = [
    "Base",
    "Database",
    "DatabaseError",
    "Events",
    "EventsExtended",
    "EventsPosted",
    "Images",
    "Info",
    "Links",
    "Tags",
    "large_binary_to_bytes",
]


class DatabaseError(Exception):
    """Exception raised for errors connecting to the database."""


# pylint: disable=R0903  # Too few public methods
class Base(saorm.DeclarativeBase):
    """Declarative base class for the database tables."""


class Info(Base):  # pylint: disable=R0903  # Too few public methods
    """Declarative class for the **info** table."""

    __tablename__ = "info"

    id_int: saorm.Mapped[int] = saorm.mapped_column(primary_key=True)
    key: saorm.Mapped[str] = saorm.mapped_column(
        sa.String(30),
        index=True,
        unique=True,
        nullable=False,
    )
    value: saorm.Mapped[str] = saorm.mapped_column(sa.String(200))

    def __repr__(self) -> str:
        """Return a string representation of a Info object."""
        return (
            f"<Info>(id_int={self.id_int!r}, key={self.key!r}, "
            f"value={self.value!r}"
        )


class Events(Base):  # pylint: disable=R0903  # Too few public methods
    """Declarative class for the **events** table."""

    __tablename__ = "events"

    id_int: saorm.Mapped[int] = saorm.mapped_column(primary_key=True)
    id_uuid: saorm.Mapped[UUID] = saorm.mapped_column(
        index=True,
        unique=True,
        nullable=False,
    )
    slugTitle: saorm.Mapped[str] = saorm.mapped_column(
        index=True,
        nullable=False,
    )
    date: saorm.Mapped[datetime.date] = saorm.mapped_column(index=True)
    month: saorm.Mapped[int] = saorm.mapped_column(sa.SmallInteger)
    day: saorm.Mapped[int] = saorm.mapped_column(sa.SmallInteger)
    langcode: saorm.Mapped[str] = saorm.mapped_column(sa.String(2))
    title: saorm.Mapped[str]
    otd: saorm.Mapped[str]
    description: saorm.Mapped[str]
    NSFW: saorm.Mapped[bool]

    # Add composed index:
    __table_args__ = (sa.Index("monthDay", "month", "day"),)

    images: saorm.Mapped[list["Images"]] = saorm.relationship(
        primaryjoin="and_(Events.id_int==Images.event_id_int,"
        "Events.id_uuid==Images.event_id_uuid)",
        backref="event",
        lazy="selectin",
    )

    links: saorm.Mapped[list["Links"]] = saorm.relationship(
        primaryjoin="and_(Events.id_int==Links.event_id_int,"
        "Events.id_uuid==Links.event_id_uuid)",
        backref="event",
        lazy="selectin",
    )

    tags: saorm.Mapped[list["Tags"]] = saorm.relationship(
        primaryjoin="and_(Events.id_int==Tags.event_id_int,"
        "Events.id_uuid==Tags.event_id_uuid)",
        backref="event",
        lazy="selectin",
    )

    extended: saorm.Mapped["EventsExtended"] = saorm.relationship(
        primaryjoin="and_(Events.id_int==EventsExtended.event_id_int,"
        "Events.id_uuid==EventsExtended.event_id_uuid)",
        backref="event",
        lazy="selectin",
    )

    posted: saorm.Mapped[list["EventsPosted"]] = saorm.relationship(
        primaryjoin="and_(Events.id_int==EventsPosted.event_id_int,"
        "Events.id_uuid==EventsPosted.event_id_uuid)",
        backref="event",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        """Return a string representation of a Events object."""
        return (
            f"<Events>(id_uuid={self.id_uuid!r}, "
            f"slugTitle={self.slugTitle!r} ...)"
        )


class Images(Base):  # pylint: disable=R0903  # Too few public methods
    """Declarative class for the **images** table."""

    __tablename__ = "images"

    id_int: saorm.Mapped[int] = saorm.mapped_column(primary_key=True)
    event_id_int = saorm.mapped_column(sa.ForeignKey("events.id_int"))
    event_id_uuid = saorm.mapped_column(sa.ForeignKey("events.id_uuid"))
    img: saorm.Mapped[sa.LargeBinary] = saorm.mapped_column(
        sa.LargeBinary,
        nullable=True,
    )
    imgSrc: saorm.Mapped[str] = saorm.mapped_column(nullable=True)
    imgAltText: saorm.Mapped[str] = saorm.mapped_column(nullable=True)

    def __repr__(self) -> str:
        """Return a string representation of a Image object."""
        return (
            f"<Images>("
            f"event_id_uuid={self.event_id_uuid!r}, img={bool(self.img)!r}, "
            f"imgSrc={self.imgSrc!r}, imgAltText={self.imgAltText!r})"
        )


class Links(Base):  # pylint: disable=R0903  # Too few public methods
    """Declarative class for the **links** table."""

    __tablename__ = "links"

    id_int: saorm.Mapped[int] = saorm.mapped_column(primary_key=True)
    event_id_int = saorm.mapped_column(sa.ForeignKey("events.id_int"))
    event_id_uuid = saorm.mapped_column(sa.ForeignKey("events.id_uuid"))
    link: saorm.Mapped[str]

    def __repr__(self) -> str:
        """Return a string representation of a Links object."""
        return (
            f"<Links>(event_id_uuid={self.event_id_uuid!r}, "
            f"link={self.link!r})"
        )


class Tags(Base):  # pylint: disable=R0903  # Too few public methods
    """Declarative class for the **tags** table."""

    __tablename__ = "tags"

    id_int: saorm.Mapped[int] = saorm.mapped_column(primary_key=True)
    event_id_int = saorm.mapped_column(sa.ForeignKey("events.id_int"))
    event_id_uuid = saorm.mapped_column(sa.ForeignKey("events.id_uuid"))
    tag: saorm.Mapped[str]

    def __repr__(self) -> str:
        """Return a string representation of a Tags object."""
        return f"<Tags>(event_id_uuid={self.event_id_uuid!r}, tag={self.tag!r}"


class EventsExtended(Base):  # pylint: disable=R0903  # Too few public methods
    """Declarative class for the **events_extended** table."""

    __tablename__ = "events_extended"

    id_int: saorm.Mapped[int] = saorm.mapped_column(primary_key=True)

    # We use unique = try in the foreigners keys to force a 1 to 1 relation
    event_id_int = saorm.mapped_column(
        sa.ForeignKey("events.id_int"),
        unique=True,
    )
    event_id_uuid = saorm.mapped_column(
        sa.ForeignKey("events.id_uuid"),
        unique=True,
    )
    base_event_url: saorm.Mapped[str] = saorm.mapped_column(nullable=True)
    event_url: saorm.Mapped[str] = saorm.mapped_column(nullable=True)
    base_event_img_url: saorm.Mapped[str] = saorm.mapped_column(nullable=True)
    img_url: saorm.Mapped[str] = saorm.mapped_column(nullable=True)
    first_stored_date: saorm.Mapped[datetime.date] = saorm.mapped_column(
        nullable=True,
    )
    first_stored_timestamp: saorm.Mapped[datetime.datetime] = (
        saorm.mapped_column(nullable=True)
    )
    stored_date: saorm.Mapped[datetime.date] = saorm.mapped_column(
        nullable=True,
    )
    stored_timestamp: saorm.Mapped[datetime.datetime] = saorm.mapped_column(
        nullable=True,
    )
    apc_version: saorm.Mapped[str]

    def __repr__(self) -> str:
        """Return a string representation of a EventsExtended object."""
        return (
            f"<EventsExtended>("
            f"event_id_uuid={self.event_id_uuid!r}, "
            f"apc_version={self.apc_version!r}, event_url={self.event_url!r}, "
            f"img_url={self.img_url!r}, "
            f"first_stored_timestamp={self.first_stored_timestamp!r}, "
            f"stored_timestamp={self.stored_timestamp!r})"
        )


class EventsPosted(Base):  # pylint: disable=R0903  # Too few public methods
    """Declarative class for the **events_posted** table."""

    __tablename__ = "events_posted"

    id_int: saorm.Mapped[int] = saorm.mapped_column(primary_key=True)

    event_id_int = saorm.mapped_column(sa.ForeignKey("events.id_int"))
    event_id_uuid = saorm.mapped_column(sa.ForeignKey("events.id_uuid"))

    url: saorm.Mapped[str] = saorm.mapped_column(nullable=True, unique=True)
    date: saorm.Mapped[datetime.date] = saorm.mapped_column(nullable=True)
    timestamp: saorm.Mapped[datetime.datetime] = saorm.mapped_column(
        nullable=True,
    )

    def __repr__(self) -> str:
        """Return a string representation of a EventsPosted object."""
        return (
            f"<EventsPosted>("
            f"event_id_uuid={self.event_id_uuid!r}, "
            f"url={self.url!r}, date={self.date!r}, "
            f"timestamp={self.timestamp!r})"
        )


class Database:
    """Main class of the database module."""

    database_url: str
    engine: sa.Engine
    metadata: sa.MetaData

    def __init__(
        self,
        database_url: str | None = None,
        echo: bool | None = True,
    ) -> None:
        """
        Initialize a Database object.

        Parameters
        ----------
        database_url : str or None, optional
            The database URL. When ``None``, the current value of
            ``apc_lb_conf.database`` is used.
        echo : bool or None, optional
            Whether SQLAlchemy should log all SQL statements. The
            default is ``True``.

        Notes
        -----

        .. versionchanged:: 0.11.0
           Resolve the default database URL at initialization time. Passing an
           explicit URL no longer modifies the global application configuration.
        """
        self.database_url = database_url or apc_lb_conf.database
        self.engine = sa.create_engine(self.database_url, echo=echo)
        self.metadata = Base.metadata
        if not database_exists(self.database_url):
            self.create_database()

    def __enter__(self) -> Self:
        """Return the database object for use in a context manager."""
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Dispose the engine when exiting the context manager."""
        self.engine.dispose()

    def create_database(self) -> None:
        """Create the database."""
        self.metadata.create_all(self.engine)
        with saorm.sessionmaker(self.engine)() as session:
            for key, value in (
                ("apl_lemmy_bot_version", f"{__version__}"),
                ("creation_date", f"{datetime.datetime.now(tz=datetime.UTC)}"),
                ("last_change", f"{datetime.datetime.now(tz=datetime.UTC)}"),
            ):
                info: Info = Info(key=key, value=value)
                session.add(info)
            session.commit()

    @classmethod
    def _update_last_change(cls, session: saorm.Session) -> None:
        """
        Update the ``last_change`` row in the ``info`` table.

        Parameters
        ----------
        session : ``sqlalchemy.orm.Session``
            An active session.
        """
        last_change = session.execute(
            sa.select(Info).filter_by(key="last_change"),
        ).scalar_one()
        last_change.value = f"{datetime.datetime.now(tz=datetime.UTC)}"

    @classmethod
    def _get_event_from_view(cls, view: Events) -> Event:
        """
        Create a apc_lemmy_bot.Event from a view/row.

        Parameters
        ----------
        view : Events
            The view/row used to create the event.

        Returns
        -------
        Event
            The apc_lemmy_bot.Event object created.

        """
        img_src: str | None = None
        img_alt_txt: str | None = None

        if view.images:
            img_src = view.images[0].imgSrc if view.images[0] else None
            img_alt_txt = view.images[0].imgAltText if view.images[0] else None

        return Event(
            {
                "id": str(view.id_uuid),
                "title": view.title,
                "slugTitle": view.slugTitle,
                "otd": view.otd,
                "description": view.description,
                "imgSrc": img_src,
                "imgAltText": img_alt_txt,
                "NSFW": view.NSFW,
                "date": view.date.strftime("%Y-%m-%d"),
                "links": [x.link for x in view.links],
                "tags": [x.tag for x in view.tags],
                "day": view.day,
                "month": view.month,
                "langcode": view.langcode,
            },
            base_event_url=view.extended.base_event_url,
            base_event_img_url=view.extended.base_event_img_url,
            event_url=view.extended.event_url,
            img_url=view.extended.img_url,
        )

    @staticmethod
    def _read_image(req: urllib.request.Request) -> bytes:
        """
        Read the image bytes from a URL request.

        Parameters
        ----------
        ``req`` : ``urllib.request.Request``
            The request to open.

        Returns
        -------
        bytes
            The response body.
        """
        with urllib.request.urlopen(req) as response:
            return cast("bytes", response.read())

    @classmethod
    def _create_view_from_event(cls, event: Event) -> Events:
        """
        Create a view/row of a event.

        Parameters
        ----------
        event : Event
            An event object.

        Returns
        -------
        Events
            A view/row of the event.

        """
        view = Events(
            id_uuid=R_UUID(event.id),
            title=event.title,
            slugTitle=event.slugTitle,
            otd=event.otd,
            description=event.description,
            NSFW=event.NSFW,
            date=event.date,
            month=event.month,
            day=event.day,
            langcode=event.langcode,
        )

        img_url_: str | None = event.get_image_url()
        img_url: str = img_url_ or ""

        view.extended = EventsExtended(
            apc_version=f"{__version__}",
            base_event_url=event.base_event_url,
            event_url=event.get_event_url(),
            base_event_img_url=event.base_event_img_url,
            img_url=img_url,
            first_stored_date=datetime.datetime.now(tz=datetime.UTC).date(),
            first_stored_timestamp=datetime.datetime.now(tz=datetime.UTC),
            stored_date=datetime.datetime.now(tz=datetime.UTC).date(),
            stored_timestamp=datetime.datetime.now(tz=datetime.UTC),
        )

        _img = None
        if event.imgSrc:
            req = urllib.request.Request(
                img_url,
                data=None,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_9_3) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/35.0.1916.47 "
                        "Safari/537.36"
                    ),
                },
            )

            # Some times we get this error:
            # ``urllib.error.URLError``: < ``urlopen`` error
            # [SSL:CERTIFICATE_VERIFY_FAILED]
            # certificate verify failed: unable to get local issuer certificate
            try:
                _img = Database._read_image(req)
            except urllib.error.URLError as err:
                logger.warning(
                    "Image download failed: %s. Retrying...",
                    err,
                )
                with urllib.request.urlopen(req) as response:
                    _img = response.read()

        if event.imgAltText or _img:
            view.images.append(
                Images(
                    img=_img,
                    imgSrc=event.imgSrc,
                    imgAltText=event.imgAltText,
                ),
            )

        for _link in event.links:
            view.links.append(Links(link=_link))
        for _tag in event.tags:
            view.tags.append(Tags(tag=_tag))

        return view

    def _insert_event_view(self, view: Events) -> None:
        """
        Insert a view/row in the database.

        Parameters
        ----------
        view : Events
            The row to insert in the database.

        Returns
        -------
        None

        """
        with saorm.sessionmaker(self.engine)() as session:
            session.add(view)
            self._update_last_change(session)
            session.commit()

    def _update_event_view(self, view: Events) -> None:
        """
        Update a view/row in the database.

        The ``first_stored_date`` and ``first_stored_timestamp`` are
        preserved from the existing row. Everything else is replaced by
        the values of ``view``.

        Parameters
        ----------
        view : Events
            The row to update in the database.

        Raises
        ------
        DatabaseError
            If the row does not exist in the database.
        """
        with saorm.sessionmaker(self.engine)() as session:
            if (
                view_from_database := self.get_view_by_id(
                    view.id_uuid, session
                )
            ) is None:
                msg = f"View/row not found for {view.id_uuid}"
                raise DatabaseError(msg)

            # Preserve the primary key so merge does an UPDATE, not an INSERT.
            view.id_int = view_from_database.id_int

            # Preserve the original creation timestamps.
            view.extended.first_stored_date = (
                view_from_database.extended.first_stored_date
            )
            view.extended.first_stored_timestamp = (
                view_from_database.extended.first_stored_timestamp
            )

            session.merge(view)
            self._update_last_change(session)
            session.commit()

    def get_views_by_month_day(
        self,
        month: int,
        day: int,
    ) -> list[Events] | None:
        """Get a list of all events in the same day and month."""
        with saorm.sessionmaker(self.engine)() as session:
            stmt_uuids = (
                sa.select(Events.id_uuid)
                .where(Events.month == month)
                .where(Events.day == day)
            )
            try:
                uuids = session.scalars(stmt_uuids).all()
            except sa.exc.NoResultFound:
                return None
            if not uuids:
                return None
            ret: list[Events] = [
                view for uuid in uuids if (view := self.get_view_by_id(uuid))
            ]
            return ret

    def get_random_dated_event(
        self,
        views: list[Events],
        date: datetime.datetime,
    ) -> Event | None:
        """
        Get a random event for a date and a list of events.

        Parameters
        ----------
        views : List[Events]
            A list of events.

        date : datetime.datetime
            The date requested.

        Returns
        -------
        Event or None
            A random event from the list, or None.

        """
        not_posted_recent = []
        not_posted = []

        for view in views:
            posted_recent = False
            # hasattr is for backward compatibility with old schema where
            # the `posted` relationship did not exist.
            if hasattr(view, "posted") and len(view.posted) > 0:
                for posted in view.posted:
                    if (
                        posted.date
                        >= (date - datetime.timedelta(days=100)).date()
                    ):
                        posted_recent = True
                        break
            else:
                not_posted.append(view)

            if not posted_recent:
                not_posted_recent.append(view)

        if len(not_posted) > 0:
            return self._get_event_from_view(random.choice(not_posted))
        if len(not_posted_recent) > 0:
            return self._get_event_from_view(random.choice(not_posted_recent))
        return None

    def update_posted_event(self, id_uuid: R_UUID, url: str) -> None:
        """Update a posted event in the database."""
        view = self.get_view_by_id(id_uuid)
        timestamp = datetime.datetime.now(tz=datetime.UTC)

        if view is None:
            msg = f"View/row not found for {id_uuid}"
            raise DatabaseError(msg)

        with saorm.sessionmaker(self.engine)() as session:
            session.execute(
                sa.insert(EventsPosted),
                [
                    {
                        "event_id_int": view.id_int,
                        "event_id_uuid": view.id_uuid,
                        "url": url,
                        "date": timestamp.date(),
                        "timestamp": timestamp,
                    },
                ],
            )
            session.commit()

    def get_view_by_id(
        self, id_uuid: R_UUID | UUID, session: saorm.Session | None = None
    ) -> Events | None:
        """
        Get the database Event object associated with a UUID.

        Parameters
        ----------
        id_uuid : R_UUID or uuid.UUID
            The UUID to look for.
        session : ``sqlalchemy.orm.Session`` or None, optional
            The SQLAlchemy session. The default is ``None``.

        Returns
        -------
        Events or None
            The event view, or ``None`` if not found.
        """

        def _get_view() -> Events | None:
            """Get the view of the event."""
            # Event:
            view: Events | None = None

            stmt_events = sa.select(Events).where(Events.id_uuid == id_uuid)
            try:
                view = _session.scalars(stmt_events).one()
            except sa.exc.NoResultFound:
                return None
            if not view:
                return None
            return view

        if session is None:
            with saorm.sessionmaker(self.engine)() as _session:
                view = _get_view()
                _session.close()
        else:
            _session = session
            view = _get_view()
        return view

    def add_event(self, event: Event, silence: bool = True) -> None:
        """
        Add a event object to the database.

        If it exists and it's not the same that is stored in the database, it
        updated it.

        Parameters
        ----------
        event : Event
            The event to be added.
        silence : bool, optional
            Whether to suppress informational log messages. The default is True.

        """

        def _ignore() -> None:
            if not silence:
                logger.info(
                    "Event %s: Unchanged in local database",
                    event.id,
                )

        def _update() -> None:
            self._update_event_view(self._create_view_from_event(event))
            if not silence:
                logger.info(
                    "Event %s: Updated in local database",
                    event.id,
                )

        def _store() -> None:
            self._insert_event_view(self._create_view_from_event(event))
            if not silence:
                logger.info(
                    "Event %s: Inserted into local database",
                    event.id,
                )

        # It's in the database ?
        view_from_database = self.get_view_by_id(R_UUID(event.id))
        event_from_database = (
            None
            if not view_from_database
            else self._get_event_from_view(view_from_database)
        )

        if event_from_database == event:
            # It was stored
            _ignore()
        elif view_from_database:
            # Stored but with changes -> update:
            _update()
        else:
            # new:
            _store()


def large_binary_to_bytes(val: bytes | sa.LargeBinary) -> bytes:
    """
    Return a binary from a large binary.

    Parameters
    ----------
    val : bytes or ``sqlalchemy.LargeBinary``
        The large binary.

    Returns
    -------
    bytes
        The binary value.

    Raises
    ------
    TypeError
        If ``val`` is not ``bytes``.
    """
    if not isinstance(val, bytes):
        msg = f"Expected bytes, got {type(val).__name__}"
        raise TypeError(msg)
    return val
