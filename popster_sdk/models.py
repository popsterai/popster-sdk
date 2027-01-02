"""Generated from the Popster.ai OpenAPI document. Do not edit."""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class _Model(BaseModel):
    """A response body, or a request body that allows more fields."""

    model_config = ConfigDict(
        extra="allow",
        validate_by_name=True,
        validate_by_alias=True,
        defer_build=True,
    )


class _Request(BaseModel):
    """A request body. Unknown fields are an error."""

    model_config = ConfigDict(
        extra="forbid",
        validate_by_name=True,
        validate_by_alias=True,
        defer_build=True,
    )


class AccessView(_Model):
    """Give the name of the user, the workspace, the role and the publish mode.

    `client` is the name of the agent or the API token, and `publish_mode` its
    limit: with `review`, each publication goes to the review queue. A browser
    session has neither.
    """

    user_id: str
    user: str
    client: str | None
    role: Literal["reader", "writer", "admin"]
    publish_mode: Literal["direct", "review"] | None
    workspace: AccessWorkspace


class AccessWorkspace(_Model):
    """Describe the workspace of the request for an agent."""

    id: str
    name: str
    time_zone: str
    main_language: str
    spoken_languages: list[str]


class Action(_Model):
    """Describe one action of a delivery: a thread part, a comment or a like.

    `scheduled_at` is the time of a thread part, or the earliest time of a
    comment. `waiting` is true while its text waits for the related post.
    """

    id: str
    kind: Literal["publish", "thread_part", "comment", "like"]
    state: Literal[
        "scheduled",
        "sending",
        "transferred",
        "published",
        "failed",
        "cancelled",
        "deleted",
    ]
    title: str | None
    text: str | None
    scheduled_at: datetime | None
    published_at: datetime | None
    url: str | None
    error: str | None
    error_dismissed_at: datetime | None = None
    warnings: list[PostWarning] | None = None
    media: list[PostMediaView] | None = None
    waiting: bool = False


class ApproveRequest(_Request):
    """Release a publication.

    `now` sends it at once. `scheduled_at` schedules it at a future time.
    Without both, each delivery keeps its time, and a past time becomes now.
    With `revision`, a publication that changed after the client read it answers
    409 `stale_content`.
    """

    scheduled_at: datetime | None = None
    now: bool = False
    revision: Annotated[str, Field(max_length=64)] | None = None


class Author(_Model):
    """Who made a publication: a user, or an agent with the name of its token."""

    kind: Literal["user", "agent"]
    user_id: str | None
    name: str


class AuthorView(_Model):
    """Describe who wrote an inbox item."""

    id: str
    name: str
    handle: str
    avatar_url: str | None
    url: str | None = None


class BestPost(_Model):
    """Give one post with its latest values and its gains in the period."""

    post: PostSummary
    metrics: dict[str, float]
    period: dict[str, float] = {}
    published_in_period: bool = True


class BilledItems(_Model):
    """Give the most items of one billed unit and the credits of one item.

    `unit` is `post_read`, `user_read` or `message_read`.
    """

    unit: str
    count: int
    credits: int


class ChannelBreakdown(_Model):
    """Give the aggregate of one metric for one channel."""

    channel_id: str
    network: str
    name: str
    source: Literal["account", "posts", "community"] | None = None
    total: float | None = None
    previous_total: float | None = None
    start_total: float | None = None
    net_change: float | None = None
    share: float | None = None
    daily_average: float | None = None
    posts: int = 0
    measured_posts: int = 0
    per_post_average: float | None = None
    views: float | None = None
    interactions: float | None = None


class ChannelChange(_Request):
    """Change the tags, the switches or the settings of a channel."""

    name: Annotated[str, Field(min_length=1, max_length=100)] | None = None
    tags: Annotated[list[str], Field(max_length=50)] | None = None
    publish_enabled: bool | None = None
    community_enabled: bool | None = None
    messages_enabled: bool | None = None
    analytics_enabled: bool | None = None
    settings: dict[str, Any] | None = None


class ChannelFollowers(_Model):
    """Give the last known follower count of one channel."""

    channel_id: str
    value: float


class ChannelRef(_Model):
    """Name one channel of the answer."""

    id: str
    network: str
    name: str
    metrics_read_at: datetime | None = None


class ChannelView(_Model):
    """Describe one connected account."""

    id: str
    network: str
    connection_label: str
    name: str
    account_name: str
    handle: str
    avatar_url: str | None
    tags: list[str]
    publish_enabled: bool
    community_enabled: bool
    messages_enabled: bool
    messages_error: str | None
    inbox_checked_at: datetime | None = None
    inbox_synced_at: datetime | None
    messages_checked_at: datetime | None = None
    messages_synced_at: datetime | None
    metrics_checked_at: datetime | None = None
    metrics_read_at: datetime | None
    analytics_enabled: bool
    status: str
    inbox_error: str | None
    settings: dict[str, Any]
    buffer_comments: bool | None = None
    other_route: PublishRoute | None = None
    capabilities: dict[str, Any]
    options_schema: dict[str, Any]
    read_costs: ReadCosts | None = None


class CommentChange(_Request):
    """Change a comment that is not sent."""

    text: Annotated[str, Field(min_length=1, max_length=10000)] | None = None
    scheduled_at: datetime | None = None


class CommentRequest(_Request):
    """Add a comment or reply under a post."""

    text: Annotated[str, Field(min_length=1, max_length=10000)]
    scheduled_at: datetime | None = None


class Comparison(_Model):
    """Describe one publication cohort of one channel or of all channels.

    `scope` is `channel` for a cohort of one channel, with its `channel_id`
    and `network`. `scope` is `all` for a cohort of all selected channels;
    then `channel_id` and `network` are null. Each metric mean uses only the
    posts that have the value. The engagement rate of `all` uses only the
    interactions that each network with views gives.
    """

    scope: Literal["channel", "all"]
    channel_id: str | None
    network: str | None
    dimension: Literal["tag", "format", "duration", "publication_time", "aspect_ratio"]
    label: str
    posts: int
    measured_posts: int
    average_age_days: float
    metrics: list[SampleMetric]
    engagement_rate: float | None
    engagement_samples: int
    engagement_metrics: list[str]


class ConnectionRoute(_Model):
    """Describe one more connection of a network, for example `business`.

    Its channels have the `provider` in their settings.
    """

    provider: str
    label: str
    configured: bool


class CountsView(_Model):
    """Count the inbox items per state."""

    new: int
    replied: int
    ignored: int


class Coverage(_Model):
    """State the scope, actual reads and usable days of one metric."""

    channel_id: str
    metric: str
    source: Literal["account", "posts", "community"] | None
    first_read: date | None
    last_read: date | None
    read_days: int
    value_days: int
    period_days: int


class CreditBalance(_Model):
    """Give the subscription balance and this workspace's use in the UTC month.

    With `unlimited`, Popster counts the use but refuses no call, and the
    other values do not apply. `remaining` is the sum of the three parts:
    `free_remaining`, `plan_remaining` and `extra`. `free_credits` is the
    monthly free amount, and `free_carry` the free credits of earlier months.
    `used` counts all credits of the month, also those of an unlimited
    subscription. The monthly allowance renews on `renews_on`. With
    `shared`, the monthly allowance and extras are shared across workspaces.
    Usage always refers to this workspace.
    """

    unlimited: bool
    remaining: int
    free_credits: int
    free_carry: int
    free_remaining: int
    plan_credits: int
    plan_remaining: int
    extra: int
    used: int
    renews_on: date
    shared: bool


class CreditCost(_Model):
    """Give the credits of one call of a network operation, or of one billed item.

    A network that bills each request and resource (X) has billed items in
    `operation`, for example `post_read`. `default_credits` is the value of
    the connector. `changed` is true when an administrator set `credits`.
    """

    network: str
    operation: str
    credits: int
    default_credits: int
    changed: bool


class DeliveriesReschedule(_Request):
    """Move selected deliveries by one offset, with their relative times intact."""

    delivery_ids: Annotated[list[str], Field(min_length=1, max_length=500)]
    offset_seconds: Annotated[int, Field(ge=-31536000, le=31536000)]


class Delivery(_Model):
    """Describe a delivery with its edit rules and audience comments.

    `editable` gives the content fields that `PATCH /deliveries/{id}` takes
    now. `editable_until` is the end of the edit time of the network.
    """

    id: str
    channel_id: str
    network: str
    origin: Literal["popster", "network"]
    overrides: DeliveryOverrides
    effective: DeliveryContent
    state: Literal[
        "scheduled",
        "sending",
        "transferred",
        "published",
        "failed",
        "cancelled",
        "deleted",
    ]
    published_at: datetime | None
    url: str | None
    error: str | None
    error_dismissed_at: datetime | None = None
    warnings: list[PostWarning] | None = None
    reschedulable: bool
    waiting: bool
    related_done_at: datetime | None
    collaborators_done_at: datetime | None
    early_at: datetime | None = None
    early_send: EarlySend | None = None
    editor: NetworkEditor | None = None
    thread: list[Action]
    comments: list[Action]
    like: Action | None
    metrics: dict[str, float]
    editable: list[Literal["title", "text", "thumbnail"]]
    editable_until: datetime | None
    replies: list[PostReply]


class DeliveryChange(_Request):
    """Change one delivery before or after its publication.

    Time and options need a delivery that is not sent. A sent delivery takes a
    change of the content fields that its network can change (`editable`).
    A sent delivery that the network has also takes a change of only
    `options.collaborators` when its channel lists `collaborators` in
    `capabilities.manual_tasks`. `options` are all options of the delivery:
    send `effective.options` with the change. An unchanged field does not
    count. With `expected`, a content change answers 409 when a named field
    has another stored value.
    """

    text: str | None = None
    title: Annotated[str, Field(max_length=500)] | None = None
    thumbnail: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    scheduled_at: datetime | None = None
    options: dict[str, Any] | None = None
    expected: ExpectedContent | None = None


class DeliveryContent(_Model):
    """The content that one delivery sends: the publication with its overrides."""

    kind: str
    title: str
    text: str
    options: dict[str, Any]
    scheduled_at: datetime | None
    media: list[PostMediaView]
    attachments: list[PostAttachmentView]
    preview_url: str | None


class DeliveryCounts(_Model):
    """Count the deliveries of a publication by state.

    The states count the deliveries of Popster. `imported` counts the
    deliveries that Popster imported from a network. "3 of 5 sent" is
    `published` of `total - imported`.
    """

    total: int
    scheduled: int
    sending: int
    transferred: int
    published: int
    failed: int
    cancelled: int
    deleted: int
    imported: int


class DeliveryDetail(_Model):
    """Describe one delivery with its publication."""

    id: str
    channel_id: str
    network: str
    origin: Literal["popster", "network"]
    overrides: DeliveryOverrides
    effective: DeliveryContent
    state: Literal[
        "scheduled",
        "sending",
        "transferred",
        "published",
        "failed",
        "cancelled",
        "deleted",
    ]
    published_at: datetime | None
    url: str | None
    error: str | None
    error_dismissed_at: datetime | None = None
    warnings: list[PostWarning] | None = None
    reschedulable: bool
    waiting: bool
    related_done_at: datetime | None
    collaborators_done_at: datetime | None
    early_at: datetime | None = None
    early_send: EarlySend | None = None
    editor: NetworkEditor | None = None
    thread: list[Action]
    comments: list[Action]
    like: Action | None
    metrics: dict[str, float]
    editable: list[Literal["title", "text", "thumbnail"]]
    editable_until: datetime | None
    replies: list[PostReply]
    publication: DeliveryPublication


class DeliveryOverrides(_Model):
    """The values of one delivery that differ from its publication. `null`: shared."""

    kind: str | None
    title: str | None
    text: str | None
    options: dict[str, Any] | None
    scheduled_at: datetime | None
    media: list[PostMediaView] | None
    comments: list[FollowUpContent] | None
    like: bool | None


class DeliveryPublication(_Model):
    """The publication of a delivery."""

    id: str
    client_ref: str | None
    related: str | None
    tags: list[str]
    stage: Literal["draft", "review", "rejected", "released"]
    origin: Literal["popster", "network"]


class DeliverySummary(_Model):
    """Describe the post of a publication on one channel.

    `state` is the state of its first post. `reschedulable` is true when
    `POST /publications/{id}/reschedule` can move it now. `early_at` is the
    time when a scheduled post with a manual task goes to its network, before
    its own time (see `manual_task_lead_minutes` of the workspace).
    `early_send` is `available` when `POST /deliveries/{id}/send-early` can
    send the post now to a network that holds it until its time, and
    `requested` until the worker sends it. `editor` is the page where the
    owner can finish a post that the network holds.
    """

    id: str
    channel_id: str
    network: str
    origin: Literal["popster", "network"]
    overrides: DeliveryOverrides
    effective: DeliveryContent
    state: Literal[
        "scheduled",
        "sending",
        "transferred",
        "published",
        "failed",
        "cancelled",
        "deleted",
    ]
    published_at: datetime | None
    url: str | None
    error: str | None
    error_dismissed_at: datetime | None = None
    warnings: list[PostWarning] | None = None
    reschedulable: bool
    waiting: bool
    related_done_at: datetime | None
    collaborators_done_at: datetime | None
    early_at: datetime | None = None
    early_send: EarlySend | None = None
    editor: NetworkEditor | None = None
    thread: list[Action]
    comments: list[Action]
    like: Action | None
    metrics: dict[str, float]


EarlySend = Literal["available", "requested"]


class ExpectedContent(_Request):
    """The stored title and text that a client read before its change."""

    title: Annotated[str, Field(max_length=500)] | None = None
    text: str | None = None


class ExportAnalytics(_Model):
    """Give the statistics of each day and the credits of this workspace only."""

    metric_snapshots: list[dict[str, Any]]
    credit_usage: list[dict[str, Any]]


class ExportAvatar(_Model):
    """Describe the picture of the workspace."""

    content_type: str
    sha256: str | None
    download_path: str


class ExportMedia(_Model):
    """Describe one media file.

    `download_path` is null when the original was deleted. An `optional` file
    can be deleted before its download: the answer is then 410.
    """

    id: str
    sha256: str
    filename: str
    type: str
    content_type: str
    size_bytes: int
    duration: float | None
    width: int | None
    height: int | None
    created_at: datetime
    original_available: bool
    original_deleted_at: datetime | None
    download_path: str | None
    optional: bool


class ExportWebhooks(_Model):
    """Give the webhooks and their deliveries of the last days."""

    post_webhooks: list[dict[str, Any]]
    post_webhook_deliveries: list[dict[str, Any]]


class ExportWorkspace(_Model):
    """Give the settings of the workspace. `reply_prompt` is the reply style."""

    id: str
    name: str
    created_at: datetime
    time_zone: str
    main_language: str
    spoken_languages: list[str]
    reply_prompt: str | None
    manual_task_lead_minutes: int
    media_retention_days: int
    avatar: ExportAvatar | None


class ExternalPost(_Model):
    """Describe a post that Popster did not send, as the network shows it.

    The text fields are empty when Popster could not read the post.
    """

    external_id: str
    url: str | None
    title: str = ""
    text: str = ""
    thumbnail_url: str | None = None
    published_at: datetime | None = None


class FollowUpComment(_Request):
    """Add a comment under the post after its publication.

    Without `scheduled_at`, the comment goes at once after the publication.
    """

    text: Annotated[str, Field(min_length=1, max_length=10000)]
    scheduled_at: datetime | None = None


class FollowUpContent(_Model):
    """A comment that goes under the post: at once, or at `scheduled_at`."""

    text: str
    scheduled_at: datetime | None


class HomeMetrics(_Model):
    """Give the key metrics of the last days.

    `followers` has each channel with a known count, for the split of the
    followers among the channels.
    """

    days: int
    items: list[KeyMetric]
    engagement_rate: RateView
    followers: list[ChannelFollowers] = []


class HomeView(_Model):
    """Give all parts of the dashboard."""

    inbox_new: int
    inbox: list[InboxItemView]
    metrics: HomeMetrics
    next_posts: list[PublicationSummary]
    last_published: list[PublicationSummary]
    attention_posts: list[PublicationSummary]
    reconnect_channels: list[ChannelView]
    manual_tasks: list[ManualTask]
    webhook_failures: list[WebhookFailure] | None = None


class ImportRequest(_Request):
    """Name a public HTTPS file. The file name and type are optional."""

    url: Annotated[str, Field(min_length=1, max_length=4096)]
    name: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    content_type: (
        Annotated[str, Field(pattern="^[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+$")]
        | None
    ) = None
    duration: Annotated[float, Field(ge=0)] | None = None


class InboxGroupCursor(_Model):
    """Continue after the last entry of a page, including equal times."""

    before_at: datetime
    before_id: str


class InboxGroupItems(_Model):
    """Return items of one group, newest first, and the cursor for the next page."""

    items: list[InboxItemView]
    next_cursor: InboxGroupCursor | None


class InboxGroupPage(_Model):
    """Return groups and the cursor for the next page."""

    groups: list[InboxGroupView]
    next_cursor: InboxGroupCursor | None


class InboxGroupPost(_Model):
    """Give the short post card above a group of comments."""

    title: str
    text: str
    thumbnail_url: str | None


class InboxGroupView(_Model):
    """Keep comments from all channels of one post together.

    `items` has the latest items only when `next_cursor` is not null. `count`
    is the number of all items of the group that match the filters.
    """

    items: list[InboxItemView]
    next_cursor: InboxGroupCursor | None
    id: str
    post_group_id: str | None
    count: int
    last_activity_at: datetime
    post: InboxGroupPost | None


class InboxItemView(_Model):
    """Describe one comment, mention or message."""

    id: str
    channel_id: str
    network: str
    kind: str
    state: Literal["new", "replied", "ignored"]
    text: str
    url: str | None
    created_at: datetime
    author: AuthorView
    own: bool
    liked: bool
    like_count: int | None
    parent_id: str | None
    depth: int = 0
    post: InboxPost | None = None
    can_reply: bool
    can_like: bool
    can_hide: bool = False
    can_delete: bool = False
    hidden: bool = False
    deleted: bool = False
    translation: TranslationView | None = None


class InboxPost(_Model):
    """Name the post of Popster that an inbox item is under."""

    id: str
    title: str
    text: str
    url: str | None


class InboxTarget(_Model):
    """Name the comment or post conversation for an internal link."""

    item_id: str


class Insights(_Model):
    """Give comparisons from post totals at the selected end date."""

    timezone: str
    comparisons: list[Comparison] | None = None
    weekly: WeeklyReport


class InteractionPart(_Model):
    """Give one interaction metric that contributes to the engagement rate."""

    name: str
    total: float


class KeyMetric(_Model):
    """Give the total of one metric and the total of the period before.

    `values` has one value per day of all channels together, for a small
    line; `null` where no channel has a value. `change` is the gain of a
    level in the period: the last value minus the first value of each channel
    with two values, so a channel that starts in the period adds no gain. It
    is `null` for a flow and without two values.
    """

    name: str
    kind: str
    total: float
    previous_total: float | None
    change: float | None
    values: list[float | None]


class ManualTask(_Model):
    """Ask the owner to do a step by hand on the network of a post.

    `related_video`: set `related_post` (the full video) as the related video
    of the Short `post`. `collaborators`: invite the `collaborators` handles
    to `post`. `page` is the page of the network where the owner does it, and
    `page_name` the name of that site, for example `YouTube Studio`.
    """

    kind: Literal["related_video", "collaborators"]
    post: PostSummary
    related_post: PostSummary | None = None
    collaborators: list[str] | None = None
    page: str
    page_name: str


class MediaListView(_Model):
    """Return one page of stored media."""

    items: list[MediaView]
    next_cursor: str | None


class MediaReference(_Request):
    """Attach one uploaded file to a post."""

    id: str
    role: Literal["video", "image", "thumbnail", "caption"] | None = None
    language: Annotated[str, Field(max_length=20)] | None = None
    alt_text: Annotated[str, Field(max_length=4096)] = ""


class MediaVersion(_Model):
    """Describe one file of a video that has more than one."""

    id: str
    size: int
    duration: float | None
    width: int | None
    height: int | None
    url: str
    available: bool
    networks: list[str]


class MediaView(_Model):
    """Describe one stored file."""

    id: str
    name: str
    type: str
    content_type: str
    size: int
    duration: float | None
    width: int | None
    height: int | None
    sha256: str
    url: str
    available: bool
    thumbnail_url: str | None
    created_at: datetime
    last_used_at: datetime | None
    next_scheduled_at: datetime | None
    networks: list[str]
    planned_networks: list[str]
    failed_at: datetime | None = None
    failed_networks: list[str] | None = None
    titles: list[str]
    versions: list[MediaVersion] | None = None


class MetricBreakdown(_Model):
    """Give the aggregate of one metric for one cohort."""

    dimension: Literal["tag", "format", "duration", "publication_time", "aspect_ratio"]
    label: str
    posts: int = 0
    active_posts: int = 0
    measured_posts: int = 0
    period_total: float | None = None
    previous_total: float | None = None
    period_share: float | None = None
    cumulative_total: float | None = None
    average_per_post: float | None = None
    views: float | None = None
    interactions: float | None = None


class MetricDetailView(_Model):
    """Give detailed insights for one metric over the selected period."""

    metric: Literal[
        "followers",
        "posts",
        "views",
        "reach",
        "reactions",
        "comments",
        "shares",
        "saves",
        "link_clicks",
        "watch_time",
        "engagement_rate",
    ]
    kind: Literal["level", "flow", "rate"]
    start: date
    end: date
    days: list[date]
    channels: list[ChannelRef]
    summary: MetricSummary
    daily_series: list[Series]
    cumulative_series: list[Series]
    overall_daily: list[float | None] | None = None
    overall_cumulative: list[float | None] | None = None
    network_daily_series: list[NetworkSeries] | None = None
    network_cumulative_series: list[NetworkSeries] | None = None
    by_network: list[NetworkBreakdown] | None = None
    by_channel: list[ChannelBreakdown] | None = None
    breakdowns: list[MetricBreakdown] | None = None
    posts: list[MetricPost] | None = None
    coverage: list[Coverage] | None = None


class MetricPost(_Model):
    """Give one post with its period and cumulative values for one metric."""

    post: PostSummary
    published_in_period: bool
    period_value: float | None = None
    cumulative_value: float | None = None
    share: float | None = None
    metrics: dict[str, float] | None = None
    period_metrics: dict[str, float] | None = None


class MetricSummary(_Model):
    """Give the summary KPIs of one metric for the selected period."""

    total: float | None = None
    previous_total: float | None = None
    net_change: float | None = None
    daily_average: float | None = None
    peak_day: date | None = None
    peak_value: float | None = None
    per_post_average: float | None = None
    views_total: float | None = None
    interactions_total: float | None = None
    interactions: list[InteractionPart] | None = None
    active_channels: int = 0


class MetricView(_Model):
    """Give one metric: its totals and one series per channel that has it."""

    name: str
    kind: Literal["level", "flow"]
    total: float
    previous_total: float | None
    series: list[Series]
    observed_total: float | None = None


class MetricsView(_Model):
    """Give the analytics of a period."""

    start: date
    end: date
    days: list[date]
    channels: list[ChannelRef]
    metrics: list[MetricView]
    engagement_rate: RateView
    best_posts: list[BestPost]
    coverage: list[Coverage]
    insights: Insights


class ModerationRequest(_Request):
    """Apply one explicit manual comment action."""

    action: Literal["hide", "show", "delete"]


class NetworkBreakdown(_Model):
    """Give the aggregate of one metric for one social network."""

    network: str
    channels: int
    total: float | None = None
    previous_total: float | None = None
    net_change: float | None = None
    share: float | None = None
    daily_average: float | None = None
    posts: int = 0
    measured_posts: int = 0
    per_post_average: float | None = None
    views: float | None = None
    interactions: float | None = None


class NetworkEditor(_Model):
    """Name the page of a network that edits a post, for example in YouTube Studio."""

    name: str
    url: str


class NetworkSeries(_Model):
    """Give one value per day for one social network."""

    network: str
    values: list[float | None]


class NetworkView(_Model):
    """Describe one network and what it permits."""

    network: str
    label: str
    configured: bool
    connect: str
    routes: list[ConnectionRoute]
    capabilities: dict[str, Any]
    options_schema: dict[str, Any]


class OptionDataView(_Model):
    """The values that the options form of a channel reads from its network.

    `error` is the reason of the network when it cannot give them now.
    """

    data_: dict[str, Any] | None = Field(default=None, alias="data")
    error: str | None = None


class PostAttachmentView(_Model):
    """Describe a thumbnail or a caption file of a post."""

    id: str
    role: str
    language: str | None
    type: str
    thumbnail_url: str | None


class PostMediaView(_Model):
    """Describe the video or image of a post."""

    id: str
    type: str
    url: str
    thumbnail_url: str | None
    duration: float | None
    available: bool = True
    alt_text: str = ""


class PostReply(_Model):
    """Describe one comment of the audience, or of the channel, under a post.

    `id` is the ID of the inbox item: `GET /inbox/{id}` gives its thread.
    """

    id: str
    parent_id: str | None
    author_name: str
    author_handle: str
    author_avatar_url: str | None
    author_url: str | None = None
    text: str
    created_at: datetime
    own: bool
    liked: bool
    like_count: int | None
    state: str
    url: str | None
    can_like: bool = False


class PostSummary(_Model):
    """Name one post on a channel for a list, a chart or a conversation."""

    id: str
    publication_id: str
    delivery_id: str
    channel_id: str
    network: str
    kind: str
    title: str
    text: str
    preview_url: str | None
    url: str | None
    published_at: datetime | None


class PostWarning(_Model):
    """A step that failed after the network accepted the post.

    The post is on the network. `step` is `ai_flag`, `thumbnail`,
    `captions`, `playlist` or `link`. A change of the thumbnail of the sent
    post does the `thumbnail` step again.
    """

    step: Literal["ai_flag", "thumbnail", "captions", "playlist", "link"]
    message: str


class Problem(_Model):
    """One reason why a request cannot be done.

    `channel` is `None` for the request. `field` is a path in the request
    body, for example `media[0].alt_text`, or `None`.
    """

    channel: str | None = None
    field: str | None = None
    code: ProblemCode
    message: str


ProblemCode = Literal[
    "kind_unsupported",
    "text_required",
    "text_too_long",
    "title_required",
    "title_too_long",
    "media_required",
    "media_not_allowed",
    "media_mismatch",
    "media_unknown",
    "media_deleted",
    "too_many_images",
    "image_type",
    "file_too_large",
    "video_too_long",
    "video_format",
    "alt_text_unsupported",
    "alt_text_too_long",
    "thread_unsupported",
    "option_required",
    "option_invalid",
    "tag_invalid",
    "channel_unknown",
    "channel_required",
    "channel_disabled",
    "channel_reconnect",
    "related_missing",
    "related_network_unknown",
    "related_not_public",
    "time_required",
    "time_not_allowed",
    "time_past",
    "time_invalid",
    "invalid_state",
    "not_editable",
    "edit_window_ended",
    "stale_content",
    "network_refused",
    "no_credits",
    "review_required",
    "workspace_unavailable",
    "invalid_request",
    "unauthorized",
    "confirmation_required",
    "second_factor_required",
    "forbidden",
    "not_found",
    "conflict",
    "too_large",
    "rate_limited",
    "failed",
]


class ProductIssue(_Model):
    """Maintainer-authored information about a shared issue."""

    id: str
    title: str
    summary: str
    kind: Literal["bug", "feature", "improvement", "question"]
    component: str
    priority: Literal["low", "normal", "high", "critical"]
    status: Literal[
        "new", "reviewing", "planned", "in_progress", "fixed", "answered", "declined"
    ]
    github_number: int | None
    github_state: Literal["open", "closed"] | None = None
    workaround: str
    release_version: str
    created_at: datetime
    updated_at: datetime


class ProductReport(_Model):
    """One private report, with public issue details only after publication.

    `history` starts with the status of the new report. `unread` tells that the
    team has news that the member did not open. `outcome` is the answer of the
    member to the last fix or answer.
    """

    id: str
    kind: Literal["bug", "feature", "improvement", "question", "security"]
    body_: str = Field(alias="body")
    component: str
    token_name: str | None
    diagnostics: ReportDiagnosticsOut
    created_at: datetime
    updated_at: datetime
    status: Literal[
        "new", "reviewing", "planned", "in_progress", "fixed", "answered", "declined"
    ]
    history: list[ReportStatusChange]
    unread: bool
    outcome: Literal["solved", "not_solved"] | None
    issue: ProductIssue | None
    image_ids: list[str] | None = None
    replies: list[ReportReply]
    suggestion: ReportDoc | None


class Publication(_Model):
    """Describe a publication with the metrics and comments of its deliveries."""

    id: str
    client_ref: str | None
    related: str | None
    related_publication_id: str | None
    stage: Literal["draft", "review", "rejected", "released"]
    origin: Literal["popster", "network"]
    author: Author
    review: Review | None
    submitted_at: datetime | None
    released_at: datetime | None
    kind: str
    title: str
    text: str
    options: dict[str, Any]
    media: list[PostMediaView]
    attachments: list[PostAttachmentView]
    comments: list[FollowUpContent]
    like: bool
    thread: list[ThreadPartContent]
    tags: list[str]
    scheduled_at: datetime | None
    preview_url: str | None
    repeat_series_id: str | None
    replaceable: bool
    summary: DeliveryCounts
    revision: str
    created_at: datetime
    updated_at: datetime
    deliveries: list[Delivery]
    manual_tasks: list[ManualTask] | None = None


class PublicationCancel(_Request):
    """Cancel deliveries that are not sent. Without `deliveries`: all of them."""

    deliveries: Annotated[list[str], Field(min_length=1, max_length=100)] | None = None


class PublicationChange(_Request):
    """Change the tags or the related publication. An empty `related` removes it."""

    tags: Annotated[list[str], Field(max_length=50)] | None = None
    related: Annotated[str, Field(max_length=200)] | None = None


class PublicationCounts(_Model):
    """Count the publications by stage, and the released ones by state."""

    draft: int
    review: int
    rejected: int
    scheduled: int
    failed: int


class PublicationCreate(_Request):
    """Create one publication with one delivery per target channel.

    Without `stage`, the publication is released: it is sent at
    `scheduled_at`, or now. `draft` keeps it for the owner. `review` puts it
    in the review queue. A token in review mode always gives `review`.
    """

    kind: Literal["video", "reel", "short", "image", "text"] = "video"
    title: Annotated[str, Field(max_length=500)] = ""
    text: Annotated[str, Field(max_length=65000)] = ""
    options: dict[str, Any] = Field(default_factory=dict)
    scheduled_at: datetime | None = None
    media: Annotated[list[MediaReference], Field(max_length=35)] = Field(
        default_factory=list
    )
    tags: Annotated[list[str], Field(max_length=50)] = Field(default_factory=list)
    comments: Annotated[list[FollowUpComment], Field(max_length=10)] = Field(
        default_factory=list
    )
    like: bool = False
    overrides: dict[str, PublicationOverride] = Field(default_factory=dict)
    thread: Annotated[list[PublicationThreadPart], Field(max_length=24)] = Field(
        default_factory=list
    )
    client_ref: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    related: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    stage: Literal["draft", "review", "released"] = "released"
    channels: Annotated[list[str], Field(max_length=100)] = Field(default_factory=list)
    channel_tags: Annotated[list[str], Field(max_length=50)] = Field(
        default_factory=list
    )
    match: Literal["all", "any"] = "any"


class PublicationCreated(_Model):
    """Give the publication of a request. `created` is false for a repeat."""

    publication: Publication
    created: bool


class PublicationOverride(_Request):
    """Change the content for one channel or for all channels of one network.

    `kind` selects the format on this channel, for example `reel` on
    Instagram when the publication is a `video`. `options` merge key by key
    with the shared options.
    """

    kind: Literal["video", "reel", "short", "image", "text"] | None = None
    text: str | None = None
    title: str | None = None
    scheduled_at: datetime | None = None
    options: dict[str, Any] | None = None
    comments: Annotated[list[FollowUpComment], Field(max_length=10)] | None = None
    like: bool | None = None
    media: Annotated[list[MediaReference], Field(max_length=35)] | None = None
    thread: Annotated[list[PublicationThreadPart], Field(max_length=24)] | None = None


class PublicationPage(_Model):
    """Give one page of publications and the cursor of the next page."""

    items: list[PublicationSummary]
    next_cursor: str | None


class PublicationProblems(_Model):
    """Give all reasons why a request does not fit its channels."""

    problems: list[Problem]


class PublicationReplace(_Request):
    """Replace the content and the channels of a publication that is not sent.

    The publication keeps its stage, `client_ref` and `related`. The shared
    `thread` replaces the thread parts; a channel cannot have its own thread.
    """

    kind: Literal["video", "reel", "short", "image", "text"] = "video"
    title: Annotated[str, Field(max_length=500)] = ""
    text: Annotated[str, Field(max_length=65000)] = ""
    options: dict[str, Any] = Field(default_factory=dict)
    scheduled_at: datetime | None = None
    media: Annotated[list[MediaReference], Field(max_length=35)] = Field(
        default_factory=list
    )
    tags: Annotated[list[str], Field(max_length=50)] = Field(default_factory=list)
    comments: Annotated[list[FollowUpComment], Field(max_length=10)] = Field(
        default_factory=list
    )
    like: bool = False
    overrides: dict[str, PublicationOverride] = Field(default_factory=dict)
    thread: Annotated[list[PublicationThreadPart], Field(max_length=24)] = Field(
        default_factory=list
    )
    channels: Annotated[list[str], Field(min_length=1, max_length=100)]
    revision: Annotated[str, Field(max_length=64)] | None = None


class PublicationReschedule(_Request):
    """Set the time of deliveries. Without `deliveries`: all that can move."""

    scheduled_at: datetime
    deliveries: Annotated[list[str], Field(min_length=1, max_length=100)] | None = None


class PublicationSummary(_Model):
    """Describe a publication in a list."""

    id: str
    client_ref: str | None
    related: str | None
    related_publication_id: str | None
    stage: Literal["draft", "review", "rejected", "released"]
    origin: Literal["popster", "network"]
    author: Author
    review: Review | None
    submitted_at: datetime | None
    released_at: datetime | None
    kind: str
    title: str
    text: str
    options: dict[str, Any]
    media: list[PostMediaView]
    attachments: list[PostAttachmentView]
    comments: list[FollowUpContent]
    like: bool
    thread: list[ThreadPartContent]
    tags: list[str]
    scheduled_at: datetime | None
    preview_url: str | None
    repeat_series_id: str | None
    replaceable: bool
    summary: DeliveryCounts
    revision: str
    created_at: datetime
    updated_at: datetime
    deliveries: list[DeliverySummary]


class PublicationThreadPart(_Request):
    """Add a part after the first post of a thread."""

    kind: Literal["video", "reel", "short", "image", "text"] = "text"
    text: Annotated[str, Field(max_length=65000)] = ""
    title: Annotated[str, Field(max_length=500)] = ""
    media: Annotated[list[MediaReference], Field(max_length=35)] = Field(
        default_factory=list
    )
    options: dict[str, Any] = Field(default_factory=dict)


class PublishRoute(_Model):
    """Describe the other connection that can publish the posts of a channel."""

    provider: str
    label: str
    saved: bool


class RateView(_Model):
    """Give the engagement rate: interactions divided by views."""

    total: float | None
    previous_total: float | None


class ReadCost(_Model):
    """Give the most credits of one read and of one day of automatic reads.

    `items` are the most billed items of one read, and `credits` is their
    cost. `daily_items` and `daily_credits` are the upper bounds for one day
    of automatic reads.
    """

    items: list[BilledItems]
    credits: int
    daily_items: list[BilledItems]
    daily_credits: int


class ReadCosts(_Model):
    """Give the cost of each read of a channel on a network that bills reads."""

    community: ReadCost | None = None
    messages: ReadCost | None = None
    analytics: ReadCost | None = None


class ReminderRequest(_Request):
    """Set a bounded plan in local calendar days."""

    count: Annotated[int, Field(ge=1, le=100)]
    end_at: datetime | None = None
    end_date: date | None = None
    interval_days: Annotated[int, Field(ge=1, le=365)]
    time_zone: Annotated[str, Field(max_length=100)] | None = None
    first_at: datetime | None = None
    first_local: datetime | None = None


class ReminderView(_Model):
    """Describe the saved plan and each reminder publication."""

    id: str
    time_zone: str
    interval_days: int
    reminder_count: int
    end_at: datetime
    cancelled_at: datetime | None
    group_ids: list[str]


class ReplyAccountView(_Model):
    """Name a channel that can send a reply."""

    channel_id: str
    name: str
    avatar_url: str | None


class ReplyPromptBody(_Request):
    """Replace the style part of the reply suggestion prompt."""

    text: Annotated[str, Field(min_length=1, max_length=2000)]


class ReplyPromptView(_Model):
    """Give the style part of the reply suggestion prompt of the workspace.

    `custom` is false when the workspace uses `default_text`, which changes
    with new versions of Popster. `available` is false without a model.
    """

    text: str
    default_text: str
    max_length: int
    custom: bool
    available: bool


class ReplyRequest(_Request):
    """Answer an inbox item."""

    text: Annotated[str, Field(min_length=1, max_length=10000)]
    channel_id: str | None = None


class ReplyRules(_Model):
    """Say how a reply to the selected item must look.

    `accounts` are the channels that can send the reply. The channel of the
    item is first. Other channels of the network are there when the network
    lets an other account answer a public comment.
    """

    mention: str
    limit: int | None
    can_reply: bool
    can_like: bool
    reply_supported: bool = True
    accounts: list[ReplyAccountView] | None = None


class ReportDiagnostics(_Request):
    """Optional, deliberately narrow context. No paths, identifiers or raw errors."""

    page: Annotated[str, Field(max_length=80, pattern="^[\\w ._:/-]*$")] | None = None
    browser: Annotated[str, Field(max_length=80, pattern="^[\\w ._:/-]*$")] | None = (
        None
    )
    operation: Annotated[str, Field(max_length=80, pattern="^[\\w ._:/-]*$")] | None = (
        None
    )
    code: Annotated[str, Field(max_length=80, pattern="^[\\w ._:/-]*$")] | None = None


class ReportDiagnosticsOut(_Model):
    """Technical details provided by the reporter."""

    page: str | None = None
    browser: str | None = None
    operation: str | None = None
    code: str | None = None


class ReportDoc(_Model):
    """A verified excerpt from the published documentation."""

    id: str
    title: str
    url: str
    excerpt: str


class ReportListResponse(_Model):
    """One page of a member's reports or the public issue board.

    `unread` counts all reports of the member with news. Without a
    `github_repository`, the product has no public board on GitHub.
    """

    reports: list[ProductReport]
    issues: list[ProductIssue]
    docs: list[ReportDoc]
    more: bool
    unread: int
    agent_policy: Literal["always", "ask", "never"]
    ai_enabled: bool
    github_repository: str | None


class ReportReply(_Model):
    """One message in a report's private conversation."""

    id: str
    staff: bool
    image_ids: list[str] | None = None
    body_: str = Field(alias="body")
    created_at: datetime


class ReportStatusChange(_Model):
    """A status that the reporter could see, and its time."""

    status: Literal[
        "new", "reviewing", "planned", "in_progress", "fixed", "answered", "declined"
    ]
    created_at: datetime


class ResolvedIds(_Model):
    """Give the publication, the delivery and the action of an ID."""

    publication_id: str
    delivery_id: str | None
    action_id: str | None


class Review(_Model):
    """The result of the last review: the reason of a reject."""

    note: str
    reviewed_at: datetime | None
    reviewed_by: str | None


class SampleMetric(_Model):
    """Give a measured total and mean with their sample count."""

    name: str
    total: float
    average: float
    samples: int


class SavedReplyBody(_Request):
    """Create or replace one workspace reply."""

    name: Annotated[str, Field(min_length=1, max_length=100)]
    text: Annotated[str, Field(min_length=1, max_length=10000)]
    suggest: bool = False


class SavedReplyView(_Model):
    """Return the stable identifier of a saved reply."""

    name: str
    text: str
    suggest: bool = False
    id: str


class Series(_Model):
    """Give one value per day for one channel. `null` means no value."""

    channel_id: str
    values: list[float | None]
    source: Literal["account", "posts", "community"] | None = None


class StorageFile(_Model):
    """Describe one original that a workspace stores.

    `delete_at` is the time of the automatic deletion, or null while the file
    is kept. `kept_reason` tells why the file cannot be deleted now.
    """

    id: str
    name: str
    type: Literal["video", "image", "file"]
    size: int
    thumbnail_url: str | None
    last_used_at: datetime
    delete_at: datetime | None
    kept_reason: str | None


class StorageFileList(_Model):
    """Return one page of stored originals, the largest first."""

    items: list[StorageFile]
    next_cursor: str | None


class StoragePart(_Model):
    """Count the bucket files of one kind."""

    kind: Literal["video", "image", "file", "preview"]
    files: int
    bytes: int


class StorageView(_Model):
    """Give the storage of the current workspace, its limit and its retention.

    `limit_bytes` is null when no limit applies to the workspace. Popster
    deletes an original `retention_days` after its last use. With `shared`,
    the ceiling reflects the remaining capacity of the subscription.
    """

    bytes: int
    files: int
    parts: list[StoragePart]
    limit_bytes: int | None
    retention_days: int
    shared: bool


class SubmitReportRequest(_Request):
    """Submit a product report, follow a known issue or reply to a report."""

    body_: Annotated[str, Field(max_length=3000)] = Field(default="", alias="body")
    kind: Literal["bug", "feature", "improvement", "question", "security"] = "bug"
    component: Annotated[str, Field(max_length=80, pattern="^[\\w ._:/-]*$")] = ""
    diagnostics: ReportDiagnostics | None = None
    issue_id: Annotated[str, Field(max_length=64)] | None = None
    report_id: Annotated[str, Field(max_length=64)] | None = None
    doc_id: Annotated[str, Field(max_length=120)] | None = None
    allow_ai: bool = False
    confirmed: bool = False


class SuggestionsRequest(_Request):
    """Replace the reply suggestions of an inbox item."""

    suggestions: Annotated[list[str], Field(max_length=5)]


class SuggestionsView(_Model):
    """Give the reply suggestions of an item.

    `translation` is the translation that the same answer of the model gave.
    """

    suggestions: list[str]
    translation: TranslationView | None = None


class TagChange(_Request):
    """Give a tag a new name, a different colour key, or both."""

    name: Annotated[str, Field(min_length=1, max_length=51)] | None = None
    color: Annotated[int, Field(ge=1, le=12)] | None = None


class TagView(_Model):
    """Describe one tag. `color` is a key of the design system, 1 to 12.

    `uses` is the count of publications, channels and templates with the tag.
    """

    id: str
    name: str
    color: int
    uses: int = 0


class TagsView(_Model):
    """List tags, the most used first."""

    tags: list[TagView]


class TemplateContent(_Request):
    """Name reusable content. Channels and media are chosen for each use."""

    name: Annotated[str, Field(min_length=1, max_length=100)]
    kind: Literal["video", "reel", "short", "image", "text"] = "text"
    title: Annotated[str, Field(max_length=500)] = ""
    text: Annotated[str, Field(max_length=65000)] = ""
    tags: Annotated[list[str], Field(max_length=50)] = Field(default_factory=list)
    options: dict[str, Any] = Field(default_factory=dict)


class TemplateView(_Model):
    """Describe a saved template."""

    name: str
    kind: Literal["video", "reel", "short", "image", "text"] = "text"
    title: str = ""
    text: str = ""
    tags: list[str] | None = None
    options: dict[str, Any] | None = None
    id: str
    updated_at: datetime


class ThreadPartContent(_Model):
    """One part of the shared thread, after the first post."""

    kind: str
    title: str
    text: str
    options: dict[str, Any]
    media: list[PostMediaView]
    attachments: list[PostAttachmentView]


class ThreadView(_Model):
    """Give the conversation of an inbox item, with the post at the top.

    `post_media` has the videos and images of `post`. It is empty for a post
    that Popster did not send.
    """

    item_id: str
    channel_id: str
    network: str
    post: PostSummary | None
    post_media: list[PostMediaView] | None = None
    external_post: ExternalPost | None
    comments: list[InboxItemView]
    reply: ReplyRules
    suggestions: list[str]
    can_translate: bool = False


class TranslationView(_Model):
    """Give the text of an inbox item in the main language of the workspace."""

    language: str
    text: str


class UploadRequest(_Request):
    """Describe the file that the upload URL takes."""

    name: Annotated[str, Field(min_length=1, max_length=200)]
    content_type: (
        Annotated[str, Field(pattern="^[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+$")]
        | None
    ) = None
    duration: Annotated[float, Field(ge=0)] | None = None


class UploadTicket(_Model):
    """Give the URL that takes the file with `PUT`, in one or more parts."""

    upload_url: str
    media_id: str | None = None
    expires_at: datetime
    max_bytes: int
    part_bytes: int


class WebhookFailure(_Model):
    """Give the failed deliveries that an admin can recover from Home."""

    id: str
    name: str
    failed_count: int


class WeeklyNetwork(_Model):
    """Give observed gains for one network over seven days."""

    network: str
    published_posts: int
    measured_posts: int
    read_days: int
    metrics: list[SampleMetric]


class WeeklyReport(_Model):
    """Give a short report for seven days through the selected end date."""

    start: date
    end: date
    networks: list[WeeklyNetwork]


class WorkspaceExport(_Model):
    """Give all data of a workspace at one moment.

    `excluded` tells what the export leaves out. `schema_version` changes when
    a field changes its meaning or goes away.
    """

    schema_version: int
    exported_at: datetime
    workspace: ExportWorkspace
    members: list[dict[str, Any]]
    invitations: list[dict[str, Any]]
    channels: list[dict[str, Any]]
    tags: list[dict[str, Any]]
    templates: list[dict[str, Any]]
    saved_replies: list[dict[str, Any]]
    publications: list[dict[str, Any]]
    inbox: list[dict[str, Any]]
    analytics: ExportAnalytics
    webhooks: ExportWebhooks
    media: list[ExportMedia]
    excluded: list[str]
    notes: list[str]


__all__ = [
    "AccessView",
    "AccessWorkspace",
    "Action",
    "ApproveRequest",
    "Author",
    "AuthorView",
    "BestPost",
    "BilledItems",
    "ChannelBreakdown",
    "ChannelChange",
    "ChannelFollowers",
    "ChannelRef",
    "ChannelView",
    "CommentChange",
    "CommentRequest",
    "Comparison",
    "ConnectionRoute",
    "CountsView",
    "Coverage",
    "CreditBalance",
    "CreditCost",
    "DeliveriesReschedule",
    "Delivery",
    "DeliveryChange",
    "DeliveryContent",
    "DeliveryCounts",
    "DeliveryDetail",
    "DeliveryOverrides",
    "DeliveryPublication",
    "DeliverySummary",
    "EarlySend",
    "ExpectedContent",
    "ExportAnalytics",
    "ExportAvatar",
    "ExportMedia",
    "ExportWebhooks",
    "ExportWorkspace",
    "ExternalPost",
    "FollowUpComment",
    "FollowUpContent",
    "HomeMetrics",
    "HomeView",
    "ImportRequest",
    "InboxGroupCursor",
    "InboxGroupItems",
    "InboxGroupPage",
    "InboxGroupPost",
    "InboxGroupView",
    "InboxItemView",
    "InboxPost",
    "InboxTarget",
    "Insights",
    "InteractionPart",
    "KeyMetric",
    "ManualTask",
    "MediaListView",
    "MediaReference",
    "MediaVersion",
    "MediaView",
    "MetricBreakdown",
    "MetricDetailView",
    "MetricPost",
    "MetricSummary",
    "MetricView",
    "MetricsView",
    "ModerationRequest",
    "NetworkBreakdown",
    "NetworkEditor",
    "NetworkSeries",
    "NetworkView",
    "OptionDataView",
    "PostAttachmentView",
    "PostMediaView",
    "PostReply",
    "PostSummary",
    "PostWarning",
    "Problem",
    "ProblemCode",
    "ProductIssue",
    "ProductReport",
    "Publication",
    "PublicationCancel",
    "PublicationChange",
    "PublicationCounts",
    "PublicationCreate",
    "PublicationCreated",
    "PublicationOverride",
    "PublicationPage",
    "PublicationProblems",
    "PublicationReplace",
    "PublicationReschedule",
    "PublicationSummary",
    "PublicationThreadPart",
    "PublishRoute",
    "RateView",
    "ReadCost",
    "ReadCosts",
    "ReminderRequest",
    "ReminderView",
    "ReplyAccountView",
    "ReplyPromptBody",
    "ReplyPromptView",
    "ReplyRequest",
    "ReplyRules",
    "ReportDiagnostics",
    "ReportDiagnosticsOut",
    "ReportDoc",
    "ReportListResponse",
    "ReportReply",
    "ReportStatusChange",
    "ResolvedIds",
    "Review",
    "SampleMetric",
    "SavedReplyBody",
    "SavedReplyView",
    "Series",
    "StorageFile",
    "StorageFileList",
    "StoragePart",
    "StorageView",
    "SubmitReportRequest",
    "SuggestionsRequest",
    "SuggestionsView",
    "TagChange",
    "TagView",
    "TagsView",
    "TemplateContent",
    "TemplateView",
    "ThreadPartContent",
    "ThreadView",
    "TranslationView",
    "UploadRequest",
    "UploadTicket",
    "WebhookFailure",
    "WeeklyNetwork",
    "WeeklyReport",
    "WorkspaceExport",
]
