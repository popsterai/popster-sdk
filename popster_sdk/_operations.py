"""Generated from the Popster.ai OpenAPI document. Do not edit."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

from popster_sdk._base import BaseClient, _answer, _body, _segment
from popster_sdk.models import (
    AccessView,
    ApproveRequest,
    ChannelChange,
    ChannelView,
    CommentChange,
    CommentRequest,
    CountsView,
    CreditBalance,
    CreditCost,
    DeliveriesReschedule,
    DeliveryChange,
    DeliveryDetail,
    HomeView,
    ImportRequest,
    InboxGroupItems,
    InboxGroupPage,
    InboxItemView,
    InboxTarget,
    MediaListView,
    MediaView,
    MetricDetailView,
    MetricsView,
    ModerationRequest,
    NetworkView,
    OptionDataView,
    ProductReport,
    Publication,
    PublicationCancel,
    PublicationChange,
    PublicationCounts,
    PublicationCreate,
    PublicationCreated,
    PublicationPage,
    PublicationProblems,
    PublicationReplace,
    PublicationReschedule,
    PublicationSummary,
    ReminderRequest,
    ReminderView,
    ReplyPromptBody,
    ReplyPromptView,
    ReplyRequest,
    ReportListResponse,
    ResolvedIds,
    SavedReplyBody,
    SavedReplyView,
    StorageFileList,
    StorageView,
    SubmitReportRequest,
    SuggestionsRequest,
    SuggestionsView,
    TagChange,
    TagsView,
    TemplateContent,
    TemplateView,
    ThreadView,
    TranslationView,
    UploadRequest,
    UploadTicket,
    WeeklyReport,
    WorkspaceExport,
)

if TYPE_CHECKING:
    from collections.abc import Mapping
    from datetime import date, datetime


class Operations(BaseClient):
    """One typed method for each Popster.ai API route of the client."""

    def read_access(self) -> AccessView:
        """Read who you act for: the user, the workspace with its time zone and languages, your role and your publish mode. Call it after the sign-in.

        `GET /api/v1/access`
        """
        return AccessView.model_validate(self._call("GET", "/api/v1/access"))

    def change_action(
        self, action_id: str, body: CommentChange | Mapping[str, Any]
    ) -> DeliveryDetail:
        """Edit the text or time of a comment that has not been sent.

        `PATCH /api/v1/actions/{action_id}`
        """
        return DeliveryDetail.model_validate(
            self._call(
                "PATCH",
                f"/api/v1/actions/{_segment(action_id)}",
                body=_body(CommentChange, body),
            )
        )

    def cancel_action(self, action_id: str) -> DeliveryDetail:
        """Cancel one unsent action: a post, a thread part, a comment or a like.

        `POST /api/v1/actions/{action_id}/cancel`
        """
        return DeliveryDetail.model_validate(
            self._call("POST", f"/api/v1/actions/{_segment(action_id)}/cancel")
        )

    def dismiss_action_error(self, action_id: str) -> DeliveryDetail:
        """Dismiss a failed action, or the warnings of a sent post, from Needs attention. The action keeps its state, error and warnings.

        `POST /api/v1/actions/{action_id}/dismiss-error`
        """
        return DeliveryDetail.model_validate(
            self._call("POST", f"/api/v1/actions/{_segment(action_id)}/dismiss-error")
        )

    def find_action_inbox_item(self, action_id: str) -> InboxTarget:
        """Find the inbox item of a sent comment, or the post conversation of a sent like.

        `GET /api/v1/actions/{action_id}/inbox-item`
        """
        return InboxTarget.model_validate(
            self._call("GET", f"/api/v1/actions/{_segment(action_id)}/inbox-item")
        )

    def retry_action(self, action_id: str) -> DeliveryDetail:
        """Request another attempt for a failed action. A post that cannot go to Threads or Tumblr gives its current media problems. For a sent post with warnings, do the failed steps again at once: the network keeps the post, and the steps that fail again keep their warnings.

        `POST /api/v1/actions/{action_id}/retry`
        """
        return DeliveryDetail.model_validate(
            self._call("POST", f"/api/v1/actions/{_segment(action_id)}/retry")
        )

    def list_channels(self) -> list[ChannelView]:
        """Read connected channels, routes, capabilities and independent public/private settings.

        `GET /api/v1/channels`
        """
        answer: list[ChannelView] = _answer(
            list[ChannelView], self._call("GET", "/api/v1/channels")
        )
        return answer

    def change_channel(
        self, channel_id: str, body: ChannelChange | Mapping[str, Any]
    ) -> ChannelView:
        """Change channel tags or publication, public inbox, private message and analytics switches.

        `PATCH /api/v1/channels/{channel_id}`
        """
        return ChannelView.model_validate(
            self._call(
                "PATCH",
                f"/api/v1/channels/{_segment(channel_id)}",
                body=_body(ChannelChange, body),
            )
        )

    def read_channel_options(self, channel_id: str) -> OptionDataView:
        """Read the values that the post options of a channel take from its network now, as {data, error}. The options_schema of list_channels names these keys: for a TikTok channel that does not use Buffer, data.creator has the privacy choices, the disabled interactions and the maximum video duration, and error is the posting block. A post to such a channel needs an explicit privacy setting from these choices; TikTok Business takes it for photos only and publishes videos to everyone.

        `GET /api/v1/channels/{channel_id}/options`
        """
        return OptionDataView.model_validate(
            self._call("GET", f"/api/v1/channels/{_segment(channel_id)}/options")
        )

    def read_credits(self) -> CreditBalance:
        """Read the subscription balance for network calls. The monthly allowance renews on renews_on and extra credits never expire. When shared is true, all workspaces on the subscription draw from both amounts. The used field counts only credits spent by this workspace this UTC month. With unlimited true, no call is refused. Each publish, comment, reply, like and network read costs the credits of its network (read_credit_costs); a call without enough credits fails. Popster API calls are free.

        `GET /api/v1/credits`
        """
        return CreditBalance.model_validate(self._call("GET", "/api/v1/credits"))

    def read_credit_costs(self) -> list[CreditCost]:
        """Read the credits of one call of each network operation, for example Bluesky publish. On X, the cost comes from the items that X bills: each request (post_create, post_create_link, message_create, like_create, like_delete, media_metadata) and each resource that a read returns (post_read, user_read, message_read), once a UTC day for each channel. 1000 credits are 1 euro.

        `GET /api/v1/credits/costs`
        """
        answer: list[CreditCost] = _answer(
            list[CreditCost], self._call("GET", "/api/v1/credits/costs")
        )
        return answer

    def read_delivery(self, delivery_id: str) -> DeliveryDetail:
        """Read one delivery with its publication. origin=network marks a post that Popster imported for analytics only; Popster cannot change, delete or comment on it.

        `GET /api/v1/deliveries/{delivery_id}`
        """
        return DeliveryDetail.model_validate(
            self._call("GET", f"/api/v1/deliveries/{_segment(delivery_id)}")
        )

    def change_delivery(
        self, delivery_id: str, body: DeliveryChange | Mapping[str, Any]
    ) -> DeliveryDetail:
        """Change the content, thumbnail, options or time of one delivery. options are all options of the delivery: send effective.options with the change. A sent delivery takes only the content fields of its editable list, and only until its editable_until when that is set; it also takes a change of only options.collaborators when its channel lists collaborators in capabilities.manual_tasks, with no network call and no approval, and new handles open the collaborators manual task again. Unchanged fields are ignored. Optional expected gives the title and text that you read: a content change answers 409 when the stored value differs.

        `PATCH /api/v1/deliveries/{delivery_id}`
        """
        return DeliveryDetail.model_validate(
            self._call(
                "PATCH",
                f"/api/v1/deliveries/{_segment(delivery_id)}",
                body=_body(DeliveryChange, body),
            )
        )

    def add_comment(
        self, delivery_id: str, body: CommentRequest | Mapping[str, Any]
    ) -> DeliveryDetail:
        """Add a public comment under a delivery, now or at a specified time.

        `POST /api/v1/deliveries/{delivery_id}/comments`
        """
        return DeliveryDetail.model_validate(
            self._call(
                "POST",
                f"/api/v1/deliveries/{_segment(delivery_id)}/comments",
                body=_body(CommentRequest, body),
            )
        )

    def complete_manual_task(
        self, delivery_id: str, kind: Literal["related_video", "collaborators"]
    ) -> DeliveryDetail:
        """Record that the owner did a manual task of a delivery on its network: set the related video of a Short, or invited the collaborators.

        `POST /api/v1/deliveries/{delivery_id}/manual-tasks/{kind}/done`
        """
        return DeliveryDetail.model_validate(
            self._call(
                "POST",
                f"/api/v1/deliveries/{_segment(delivery_id)}/manual-tasks/{_segment(kind)}/done",
            )
        )

    def send_delivery_early(self, delivery_id: str) -> DeliveryDetail:
        """Send a scheduled delivery to its network now, only while its early_send is available. The network holds it and publishes it at its time, so that the owner can finish it there first, for example its end screen or its collaborators. After the send, Popster cannot change its time or media.

        `POST /api/v1/deliveries/{delivery_id}/send-early`
        """
        return DeliveryDetail.model_validate(
            self._call("POST", f"/api/v1/deliveries/{_segment(delivery_id)}/send-early")
        )

    def unpublish_delivery(self, delivery_id: str) -> DeliveryDetail:
        """Delete a published delivery on its network, where supported. This changes public content.

        `POST /api/v1/deliveries/{delivery_id}/unpublish`
        """
        return DeliveryDetail.model_validate(
            self._call("POST", f"/api/v1/deliveries/{_segment(delivery_id)}/unpublish")
        )

    def read_home(
        self, *, days: int | None = None, channel: list[str] | None = None
    ) -> HomeView:
        """Read delivery attention, manual tasks, inbox items and recent metrics.

        `GET /api/v1/home`
        """
        return HomeView.model_validate(
            self._call("GET", "/api/v1/home", params={"days": days, "channel": channel})
        )

    def list_inbox(
        self,
        *,
        state: Literal["new", "replied", "ignored", "all"] | None = None,
        before: datetime | None = None,
        limit: int | None = None,
        channel: list[str] | None = None,
        tag: list[str] | None = None,
        match: Literal["all", "any"] | None = None,
        search: str | None = None,
        kind: Literal["comment", "mention", "message"] | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
    ) -> list[InboxItemView]:
        """Search public comments, mentions or private messages.

        `GET /api/v1/inbox`
        """
        answer: list[InboxItemView] = _answer(
            list[InboxItemView],
            self._call(
                "GET",
                "/api/v1/inbox",
                params={
                    "state": state,
                    "before": before,
                    "limit": limit,
                    "channel": channel,
                    "tag": tag,
                    "match": match,
                    "search": search,
                    "kind": kind,
                    "since": since,
                    "until": until,
                },
            ),
        )
        return answer

    def count_inbox(
        self,
        *,
        channel: list[str] | None = None,
        tag: list[str] | None = None,
        match: Literal["all", "any"] | None = None,
        search: str | None = None,
        kind: Literal["comment", "mention", "message"] | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
    ) -> CountsView:
        """Count new, replied and ignored items using the same filters.

        `GET /api/v1/inbox/counts`
        """
        return CountsView.model_validate(
            self._call(
                "GET",
                "/api/v1/inbox/counts",
                params={
                    "channel": channel,
                    "tag": tag,
                    "match": match,
                    "search": search,
                    "kind": kind,
                    "since": since,
                    "until": until,
                },
            )
        )

    def list_inbox_groups(
        self,
        *,
        state: Literal["new", "replied", "ignored", "all"] | None = None,
        before_at: datetime | None = None,
        before_id: str | None = None,
        limit: int | None = None,
        channel: list[str] | None = None,
        tag: list[str] | None = None,
        match: Literal["all", "any"] | None = None,
        search: str | None = None,
        kind: Literal["comment", "mention", "message"] | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
    ) -> InboxGroupPage:
        """Read conversations with stable pagination, each with its latest items. list_inbox_group_items gives the older items.

        `GET /api/v1/inbox/groups`
        """
        return InboxGroupPage.model_validate(
            self._call(
                "GET",
                "/api/v1/inbox/groups",
                params={
                    "state": state,
                    "before_at": before_at,
                    "before_id": before_id,
                    "limit": limit,
                    "channel": channel,
                    "tag": tag,
                    "match": match,
                    "search": search,
                    "kind": kind,
                    "since": since,
                    "until": until,
                },
            )
        )

    def list_inbox_group_items(
        self,
        *,
        group: str,
        state: Literal["new", "replied", "ignored", "all"] | None = None,
        before_at: datetime | None = None,
        before_id: str | None = None,
        limit: int | None = None,
        channel: list[str] | None = None,
        tag: list[str] | None = None,
        match: Literal["all", "any"] | None = None,
        search: str | None = None,
        kind: Literal["comment", "mention", "message"] | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
    ) -> InboxGroupItems:
        """Read the items of one inbox group after its next_cursor, newest first, using the same filters.

        `GET /api/v1/inbox/groups/items`
        """
        return InboxGroupItems.model_validate(
            self._call(
                "GET",
                "/api/v1/inbox/groups/items",
                params={
                    "group": group,
                    "state": state,
                    "before_at": before_at,
                    "before_id": before_id,
                    "limit": limit,
                    "channel": channel,
                    "tag": tag,
                    "match": match,
                    "search": search,
                    "kind": kind,
                    "since": since,
                    "until": until,
                },
            )
        )

    def read_reply_prompt(self) -> ReplyPromptView:
        """Read the style instructions of the reply suggestions of the workspace, and the default text.

        `GET /api/v1/inbox/reply-prompt`
        """
        return ReplyPromptView.model_validate(
            self._call("GET", "/api/v1/inbox/reply-prompt")
        )

    def change_reply_prompt(
        self, body: ReplyPromptBody | Mapping[str, Any]
    ) -> ReplyPromptView:
        """Replace the style instructions of the reply suggestions. Needs the admin role. The new suggestions use them.

        `PUT /api/v1/inbox/reply-prompt`
        """
        return ReplyPromptView.model_validate(
            self._call(
                "PUT", "/api/v1/inbox/reply-prompt", body=_body(ReplyPromptBody, body)
            )
        )

    def reset_reply_prompt(self) -> ReplyPromptView:
        """Use the default style instructions of the reply suggestions again. Needs the admin role.

        `DELETE /api/v1/inbox/reply-prompt`
        """
        return ReplyPromptView.model_validate(
            self._call("DELETE", "/api/v1/inbox/reply-prompt")
        )

    def list_saved_replies(self) -> list[SavedReplyView]:
        """Read the reusable replies of the token workspace.

        `GET /api/v1/inbox/saved-replies`
        """
        answer: list[SavedReplyView] = _answer(
            list[SavedReplyView], self._call("GET", "/api/v1/inbox/saved-replies")
        )
        return answer

    def create_saved_reply(
        self, body: SavedReplyBody | Mapping[str, Any]
    ) -> SavedReplyView:
        """Save a named reusable reply.

        `POST /api/v1/inbox/saved-replies`
        """
        return SavedReplyView.model_validate(
            self._call(
                "POST", "/api/v1/inbox/saved-replies", body=_body(SavedReplyBody, body)
            )
        )

    def change_saved_reply(
        self, reply_id: str, body: SavedReplyBody | Mapping[str, Any]
    ) -> SavedReplyView:
        """Replace a named saved reply.

        `PUT /api/v1/inbox/saved-replies/{reply_id}`
        """
        return SavedReplyView.model_validate(
            self._call(
                "PUT",
                f"/api/v1/inbox/saved-replies/{_segment(reply_id)}",
                body=_body(SavedReplyBody, body),
            )
        )

    def delete_saved_reply(self, reply_id: str) -> None:
        """Delete a reusable reply.

        `DELETE /api/v1/inbox/saved-replies/{reply_id}`
        """
        self._call("DELETE", f"/api/v1/inbox/saved-replies/{_segment(reply_id)}")

    def read_conversation(self, item_id: str) -> ThreadView:
        """Read a public thread or private message conversation and allowed actions.

        `GET /api/v1/inbox/{item_id}`
        """
        return ThreadView.model_validate(
            self._call("GET", f"/api/v1/inbox/{_segment(item_id)}")
        )

    def ignore_item(self, item_id: str) -> ThreadView:
        """Move an incoming inbox item to Ignored.

        `POST /api/v1/inbox/{item_id}/ignore`
        """
        return ThreadView.model_validate(
            self._call("POST", f"/api/v1/inbox/{_segment(item_id)}/ignore")
        )

    def like_comment(self, item_id: str) -> ThreadView:
        """Like a public comment where the native network supports it. Not available for private messages.

        `PUT /api/v1/inbox/{item_id}/like`
        """
        return ThreadView.model_validate(
            self._call("PUT", f"/api/v1/inbox/{_segment(item_id)}/like")
        )

    def unlike_comment(self, item_id: str) -> ThreadView:
        """Remove the own like from a public comment.

        `DELETE /api/v1/inbox/{item_id}/like`
        """
        return ThreadView.model_validate(
            self._call("DELETE", f"/api/v1/inbox/{_segment(item_id)}/like")
        )

    def moderate_comment(
        self, item_id: str, body: ModerationRequest | Mapping[str, Any]
    ) -> ThreadView:
        """Hide, show or delete an audience comment where supported. Never applies to private messages.

        `POST /api/v1/inbox/{item_id}/moderate`
        """
        return ThreadView.model_validate(
            self._call(
                "POST",
                f"/api/v1/inbox/{_segment(item_id)}/moderate",
                body=_body(ModerationRequest, body),
            )
        )

    def reply(self, item_id: str, body: ReplyRequest | Mapping[str, Any]) -> ThreadView:
        """Send a native text reply to the selected public comment or private message. Check kind and content before sending. channel_id selects the sending channel from reply.accounts of the thread; the default is the channel of the item.

        `POST /api/v1/inbox/{item_id}/reply`
        """
        return ThreadView.model_validate(
            self._call(
                "POST",
                f"/api/v1/inbox/{_segment(item_id)}/reply",
                body=_body(ReplyRequest, body),
            )
        )

    def restore_item(self, item_id: str) -> ThreadView:
        """Move an incoming item back to New.

        `POST /api/v1/inbox/{item_id}/restore`
        """
        return ThreadView.model_validate(
            self._call("POST", f"/api/v1/inbox/{_segment(item_id)}/restore")
        )

    def generate_reply_suggestions(self, item_id: str) -> SuggestionsView:
        """Generate draft suggestions without sending a reply. A message in an other language also gets its translation.

        `POST /api/v1/inbox/{item_id}/suggestions`
        """
        return SuggestionsView.model_validate(
            self._call("POST", f"/api/v1/inbox/{_segment(item_id)}/suggestions")
        )

    def save_reply_suggestions(
        self, item_id: str, body: SuggestionsRequest | Mapping[str, Any]
    ) -> ThreadView:
        """Replace draft reply suggestions without sending.

        `PUT /api/v1/inbox/{item_id}/suggestions`
        """
        return ThreadView.model_validate(
            self._call(
                "PUT",
                f"/api/v1/inbox/{_segment(item_id)}/suggestions",
                body=_body(SuggestionsRequest, body),
            )
        )

    def translate_item(self, item_id: str) -> TranslationView:
        """Translate an inbox item into the main language of the workspace. The source language is unknown. The result is stored and reused.

        `POST /api/v1/inbox/{item_id}/translation`
        """
        return TranslationView.model_validate(
            self._call("POST", f"/api/v1/inbox/{_segment(item_id)}/translation")
        )

    def search_media(
        self,
        *,
        q: str | None = None,
        type: Literal["video", "image", "file"] | None = None,
        available: bool | None = None,
        library: bool | None = None,
        before: str | None = None,
        limit: int | None = None,
    ) -> MediaListView:
        """Search media by file name or by the title and text of its posts, newest first. Originals expire after the unused days of the workspace retention (read_media_storage gives them); history and thumbnails remain. Set available to true for media that a new post can use. Set library to true for one item per video or image, without files used only as a thumbnail or caption. versions lists the files of a video that has several sizes, the best first.

        `GET /api/v1/media`
        """
        return MediaListView.model_validate(
            self._call(
                "GET",
                "/api/v1/media",
                params={
                    "q": q,
                    "type": type,
                    "available": available,
                    "library": library,
                    "before": before,
                    "limit": limit,
                },
            )
        )

    def import_media(self, body: ImportRequest | Mapping[str, Any]) -> MediaView:
        """Download a file of up to 2 GiB from a public HTTPS URL into the workspace, and return the stored media. Popster follows at most 5 redirects, each to a public HTTPS URL. Without name, Popster uses the last part of the URL path. Without content_type, it uses the type of the answer, else the type of the name. Use this for a file that is on the web already.

        `POST /api/v1/media/imports`
        """
        return MediaView.model_validate(
            self._call("POST", "/api/v1/media/imports", body=_body(ImportRequest, body))
        )

    def read_media_storage(self) -> StorageView:
        """Read the bucket storage of the workspace: bytes and files by kind (video, image, file, preview), the storage limit, or null without a limit, and retention_days: the unused days before Popster deletes an original. An upload that does not fit in the limit fails with 413. A file that the workspace has already adds no bytes.

        `GET /api/v1/media/storage`
        """
        return StorageView.model_validate(self._call("GET", "/api/v1/media/storage"))

    def list_storage_files(
        self, *, after: str | None = None, limit: int | None = None
    ) -> StorageFileList:
        """List the original files that the workspace stores, the largest first, one item per file. Each item gives the time of its automatic deletion, or null with the reason why the file is kept.

        `GET /api/v1/media/storage/files`
        """
        return StorageFileList.model_validate(
            self._call(
                "GET",
                "/api/v1/media/storage/files",
                params={"after": after, "limit": limit},
            )
        )

    def create_media_upload(
        self, body: UploadRequest | Mapping[str, Any]
    ) -> UploadTicket:
        """Get an upload URL for a file of up to 2 GiB, valid for one hour after the last part. Send the raw file to upload_url with HTTP PUT and no Authorization header. A file of up to part_bytes goes in one PUT: `curl --fail -T clip.mp4 "$upload_url"`. Send a larger file in parts of up to part_bytes, in order, each with the header `Content-Range: bytes FIRST-LAST/TOTAL` (LAST is included). A part that is not the last answers 202 with received; a 409 answer gives the byte to send next, and an empty PUT with `Content-Range: bytes */TOTAL` gives progress while the upload is open. The last PUT returns the stored media. If its response is lost, call read_media with the media_id from this ticket. Set name, and content_type and duration when known. Use this for a file that is too large for upload_media.

        `POST /api/v1/media/uploads`
        """
        return UploadTicket.model_validate(
            self._call("POST", "/api/v1/media/uploads", body=_body(UploadRequest, body))
        )

    def read_media(self, media_id: str) -> MediaView:
        """Read metadata and original availability for an uploaded file.

        `GET /api/v1/media/{media_id}`
        """
        return MediaView.model_validate(
            self._call("GET", f"/api/v1/media/{_segment(media_id)}")
        )

    def read_analytics(
        self,
        *,
        from_: date | None = None,
        to: date | None = None,
        channel: list[str] | None = None,
        tag: list[str] | None = None,
        match: Literal["all", "any"] | None = None,
        timezone: str | None = None,
    ) -> MetricsView:
        """Read metrics, comparisons per channel and for all channels (tag, format, length, time, proportions), data sources and coverage. Missing values differ from zero.

        `GET /api/v1/metrics`
        """
        return MetricsView.model_validate(
            self._call(
                "GET",
                "/api/v1/metrics",
                params={
                    "from": from_,
                    "to": to,
                    "channel": channel,
                    "tag": tag,
                    "match": match,
                    "timezone": timezone,
                },
            )
        )

    def read_weekly_report(
        self,
        *,
        to: date | None = None,
        channel: list[str] | None = None,
        tag: list[str] | None = None,
        match: Literal["all", "any"] | None = None,
        timezone: str | None = None,
    ) -> WeeklyReport:
        """Read the weekly report with network totals, Popster totals and usable history.

        `GET /api/v1/metrics/weekly`
        """
        return WeeklyReport.model_validate(
            self._call(
                "GET",
                "/api/v1/metrics/weekly",
                params={
                    "to": to,
                    "channel": channel,
                    "tag": tag,
                    "match": match,
                    "timezone": timezone,
                },
            )
        )

    def read_metric_detail(
        self,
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
        ],
        *,
        from_: date | None = None,
        to: date | None = None,
        channel: list[str] | None = None,
        tag: list[str] | None = None,
        match: Literal["all", "any"] | None = None,
        timezone: str | None = None,
    ) -> MetricDetailView:
        """Read detailed insights for one metric: daily additions, cumulative series, network and channel breakdowns, cohort breakdowns (tag, format, length, time, proportions), and top posts.

        `GET /api/v1/metrics/{metric}`
        """
        return MetricDetailView.model_validate(
            self._call(
                "GET",
                f"/api/v1/metrics/{_segment(metric)}",
                params={
                    "from": from_,
                    "to": to,
                    "channel": channel,
                    "tag": tag,
                    "match": match,
                    "timezone": timezone,
                },
            )
        )

    def list_networks(self) -> list[NetworkView]:
        """Read network capabilities and configured routes.

        `GET /api/v1/networks`
        """
        answer: list[NetworkView] = _answer(
            list[NetworkView], self._call("GET", "/api/v1/networks")
        )
        return answer

    def list_publications(
        self,
        *,
        stage: list[Literal["draft", "review", "rejected", "released"]] | None = None,
        status: list[
            Literal[
                "scheduled",
                "sending",
                "transferred",
                "published",
                "failed",
                "cancelled",
                "deleted",
            ]
        ]
        | None = None,
        client_ref: str | None = None,
        updated_since: datetime | None = None,
        order: Literal["time", "time_desc", "updated", "updated_asc", "submitted_asc"]
        | None = None,
        cursor: str | None = None,
        limit: int | None = None,
        from_: datetime | None = None,
        to: datetime | None = None,
        channel: list[str] | None = None,
        tag: list[str] | None = None,
        match: Literal["all", "any"] | None = None,
        search: str | None = None,
        author: Literal["user", "agent"] | None = None,
        origin: Literal["popster", "all"] | None = None,
    ) -> PublicationPage:
        """List publications by time, channel, tag, text, stage, delivery state (status) and author. Use order=submitted_asc with stage=review for the oldest requests first. client_ref matches exactly. updated_since includes edits, delivery changes and metric reads since that instant. A page has 20 items by default and at most 50; next_cursor gives the next page, also with from and to: give it as cursor. An item has its title, text, tags, time and deliveries with state, URL, error and newest metrics. read_publication gives the media, options, comments, thread and the content of each delivery.

        `GET /api/v1/publications`
        """
        return PublicationPage.model_validate(
            self._call(
                "GET",
                "/api/v1/publications",
                params={
                    "stage": stage,
                    "status": status,
                    "client_ref": client_ref,
                    "updated_since": updated_since,
                    "order": order,
                    "cursor": cursor,
                    "limit": limit,
                    "from": from_,
                    "to": to,
                    "channel": channel,
                    "tag": tag,
                    "match": match,
                    "search": search,
                    "author": author,
                    "origin": origin,
                },
            )
        )

    def create_publication(
        self, body: PublicationCreate | Mapping[str, Any]
    ) -> PublicationCreated:
        """Create a publication with one delivery per channel. Without stage or scheduled_at, Popster publishes now; stage=draft keeps it for the owner; stage=review puts it in the review queue. Review mode forces stage=review. Use client_ref to avoid duplicate creation.

        `POST /api/v1/publications`
        """
        return PublicationCreated.model_validate(
            self._call(
                "POST", "/api/v1/publications", body=_body(PublicationCreate, body)
            )
        )

    def check_publication(
        self, body: PublicationCreate | Mapping[str, Any]
    ) -> PublicationProblems:
        """Check a publication request against each target channel without saving it. Returns the problems with channel, field (for example options.privacy) and code.

        `POST /api/v1/publications/check`
        """
        return PublicationProblems.model_validate(
            self._call(
                "POST",
                "/api/v1/publications/check",
                body=_body(PublicationCreate, body),
            )
        )

    def count_publications(
        self,
        *,
        from_: datetime | None = None,
        to: datetime | None = None,
        channel: list[str] | None = None,
        tag: list[str] | None = None,
        match: Literal["all", "any"] | None = None,
        search: str | None = None,
        author: Literal["user", "agent"] | None = None,
        origin: Literal["popster", "all"] | None = None,
    ) -> PublicationCounts:
        """Count drafts, publications in review, rejected publications, and released publications with a scheduled or a failed post.

        `GET /api/v1/publications/counts`
        """
        return PublicationCounts.model_validate(
            self._call(
                "GET",
                "/api/v1/publications/counts",
                params={
                    "from": from_,
                    "to": to,
                    "channel": channel,
                    "tag": tag,
                    "match": match,
                    "search": search,
                    "author": author,
                    "origin": origin,
                },
            )
        )

    def batch_reschedule(
        self, body: DeliveriesReschedule | Mapping[str, Any]
    ) -> list[PublicationSummary]:
        """Move selected deliveries by a fixed offset; keep their relative times. All or none.

        `POST /api/v1/publications/reschedule`
        """
        answer: list[PublicationSummary] = _answer(
            list[PublicationSummary],
            self._call(
                "POST",
                "/api/v1/publications/reschedule",
                body=_body(DeliveriesReschedule, body),
            ),
        )
        return answer

    def resolve_publication(self, item_id: str) -> ResolvedIds:
        """Find the publication, delivery and action of a publication, delivery or action ID, for example an old post ID.

        `GET /api/v1/publications/resolve/{item_id}`
        """
        return ResolvedIds.model_validate(
            self._call("GET", f"/api/v1/publications/resolve/{_segment(item_id)}")
        )

    def read_publication(self, publication_id: str) -> Publication:
        """Read one publication: stage, author, review result, shared content, and each delivery with its overrides, effective content, state, thread, comments, like, metrics and replies. Also gives the open manual tasks (related video, collaborators to invite). summary counts the deliveries by state.

        `GET /api/v1/publications/{publication_id}`
        """
        return Publication.model_validate(
            self._call("GET", f"/api/v1/publications/{_segment(publication_id)}")
        )

    def replace_publication(
        self, publication_id: str, body: PublicationReplace | Mapping[str, Any]
    ) -> Publication:
        """Replace the content and channels of a publication that is not sent (replaceable=true). The stage does not change. Give the revision that you read to refuse a publication that changed since then (409 stale_content).

        `PUT /api/v1/publications/{publication_id}`
        """
        return Publication.model_validate(
            self._call(
                "PUT",
                f"/api/v1/publications/{_segment(publication_id)}",
                body=_body(PublicationReplace, body),
            )
        )

    def change_publication(
        self, publication_id: str, body: PublicationChange | Mapping[str, Any]
    ) -> Publication:
        """Change the tags or the related publication of a publication, also after it is sent. An empty related removes it.

        `PATCH /api/v1/publications/{publication_id}`
        """
        return Publication.model_validate(
            self._call(
                "PATCH",
                f"/api/v1/publications/{_segment(publication_id)}",
                body=_body(PublicationChange, body),
            )
        )

    def delete_publication(self, publication_id: str) -> None:
        """Delete a publication that is not released and was never sent.

        `DELETE /api/v1/publications/{publication_id}`
        """
        self._call("DELETE", f"/api/v1/publications/{_segment(publication_id)}")

    def release_publication(
        self, publication_id: str, body: ApproveRequest | Mapping[str, Any]
    ) -> Publication:
        """Release a draft or a rejected publication on all its channels: now=true, or a future scheduled_at, or the stored times. Only direct tokens can release. Publications in review require approval in the app (403 review_required).

        `POST /api/v1/publications/{publication_id}/approve`
        """
        return Publication.model_validate(
            self._call(
                "POST",
                f"/api/v1/publications/{_segment(publication_id)}/approve",
                body=_body(ApproveRequest, body),
            )
        )

    def cancel_publication(
        self, publication_id: str, body: PublicationCancel | Mapping[str, Any]
    ) -> Publication:
        """Cancel the named deliveries, or all deliveries that are not sent, with their remaining thread parts and follow-ups.

        `POST /api/v1/publications/{publication_id}/cancel`
        """
        return Publication.model_validate(
            self._call(
                "POST",
                f"/api/v1/publications/{_segment(publication_id)}/cancel",
                body=_body(PublicationCancel, body),
            )
        )

    def move_publication_to_drafts(
        self, publication_id: str, *, revision: str | None = None
    ) -> Publication:
        """Hold a released or rejected publication again as a draft. Only when no post is sent or held by a network.

        `POST /api/v1/publications/{publication_id}/move-to-drafts`
        """
        return Publication.model_validate(
            self._call(
                "POST",
                f"/api/v1/publications/{_segment(publication_id)}/move-to-drafts",
                params={"revision": revision},
            )
        )

    def list_reminders(self, publication_id: str) -> ReminderView | None:
        """Read the finite reminder plan of a publication and its generated publications.

        `GET /api/v1/publications/{publication_id}/reminders`
        """
        answer: ReminderView | None = _answer(
            ReminderView | None,
            self._call(
                "GET", f"/api/v1/publications/{_segment(publication_id)}/reminders"
            ),
        )
        return answer

    def create_reminders(
        self, publication_id: str, body: ReminderRequest | Mapping[str, Any]
    ) -> ReminderView:
        """Create a finite reminder plan with count, end date and named time zone. Needs a direct token.

        `POST /api/v1/publications/{publication_id}/reminders`
        """
        return ReminderView.model_validate(
            self._call(
                "POST",
                f"/api/v1/publications/{_segment(publication_id)}/reminders",
                body=_body(ReminderRequest, body),
            )
        )

    def cancel_reminders(self, publication_id: str) -> ReminderView:
        """Cancel remaining releases in the reminder plan.

        `POST /api/v1/publications/{publication_id}/reminders/cancel`
        """
        return ReminderView.model_validate(
            self._call(
                "POST",
                f"/api/v1/publications/{_segment(publication_id)}/reminders/cancel",
            )
        )

    def reschedule_publication(
        self, publication_id: str, body: PublicationReschedule | Mapping[str, Any]
    ) -> Publication:
        """Set a publication time for the named deliveries, or for all deliveries that can move.

        `POST /api/v1/publications/{publication_id}/reschedule`
        """
        return Publication.model_validate(
            self._call(
                "POST",
                f"/api/v1/publications/{_segment(publication_id)}/reschedule",
                body=_body(PublicationReschedule, body),
            )
        )

    def submit_publication(self, publication_id: str) -> Publication:
        """Put a draft or a rejected publication in the review queue of the owner.

        `POST /api/v1/publications/{publication_id}/submit`
        """
        return Publication.model_validate(
            self._call(
                "POST", f"/api/v1/publications/{_segment(publication_id)}/submit"
            )
        )

    def list_reports(
        self,
        *,
        view: Literal["mine", "issues", "features", "search"] | None = None,
        q: str | None = None,
        report_id: str | None = None,
        issue_id: str | None = None,
        offset: int | None = None,
    ) -> ReportListResponse:
        """List your reports to the Popster team, or read one with report_id. Use view=search with short, non-sensitive keywords in q to find help and known issues, and view=issues or view=features to browse. For a security problem use view=mine without a search. Read agent_policy before you submit.

        `GET /api/v1/reports`
        """
        return ReportListResponse.model_validate(
            self._call(
                "GET",
                "/api/v1/reports",
                params={
                    "view": view,
                    "q": q,
                    "report_id": report_id,
                    "issue_id": issue_id,
                    "offset": offset,
                },
            )
        )

    def submit_report(
        self, body: SubmitReportRequest | Mapping[str, Any]
    ) -> ProductReport:
        """Send a private report or a reply to the Popster team. Read agent_policy with popster_list_reports first: with never, do not send. With ask, show the exact text to the owner and set confirmed only after the approval. Leave out secrets and workspace content. Use report_id with body to reply, or issue_id to follow a known issue. For a security problem use kind=security and do not search first.

        `POST /api/v1/reports`
        """
        return ProductReport.model_validate(
            self._call("POST", "/api/v1/reports", body=_body(SubmitReportRequest, body))
        )

    def list_tags(self) -> TagsView:
        """Read all tags of the workspace, their IDs, colors and uses, the most used first.

        `GET /api/v1/tags`
        """
        return TagsView.model_validate(self._call("GET", "/api/v1/tags"))

    def change_tag(self, tag_id: str, body: TagChange | Mapping[str, Any]) -> TagsView:
        """Rename an internal tag or change its color. Needs the admin role.

        `PATCH /api/v1/tags/{tag_id}`
        """
        return TagsView.model_validate(
            self._call(
                "PATCH", f"/api/v1/tags/{_segment(tag_id)}", body=_body(TagChange, body)
            )
        )

    def delete_tag(self, tag_id: str) -> TagsView:
        """Remove a tag from all publications, channels and templates, and delete it. Needs the admin role.

        `DELETE /api/v1/tags/{tag_id}`
        """
        return TagsView.model_validate(
            self._call("DELETE", f"/api/v1/tags/{_segment(tag_id)}")
        )

    def list_templates(self) -> list[TemplateView]:
        """Read reusable workspace content templates.

        `GET /api/v1/templates`
        """
        answer: list[TemplateView] = _answer(
            list[TemplateView], self._call("GET", "/api/v1/templates")
        )
        return answer

    def create_template(
        self, body: TemplateContent | Mapping[str, Any]
    ) -> TemplateView:
        """Save a reusable content template.

        `POST /api/v1/templates`
        """
        return TemplateView.model_validate(
            self._call("POST", "/api/v1/templates", body=_body(TemplateContent, body))
        )

    def change_template(
        self, template_id: str, body: TemplateContent | Mapping[str, Any]
    ) -> TemplateView:
        """Replace a reusable content template.

        `PUT /api/v1/templates/{template_id}`
        """
        return TemplateView.model_validate(
            self._call(
                "PUT",
                f"/api/v1/templates/{_segment(template_id)}",
                body=_body(TemplateContent, body),
            )
        )

    def delete_template(self, template_id: str) -> None:
        """Delete a reusable content template.

        `DELETE /api/v1/templates/{template_id}`
        """
        self._call("DELETE", f"/api/v1/templates/{_segment(template_id)}")

    def use_template(
        self, template_id: str, body: PublicationCreate | Mapping[str, Any]
    ) -> PublicationCreated:
        """Make a publication from a template: a draft unless the body sets stage. Review mode always gives stage=review.

        `POST /api/v1/templates/{template_id}/publications`
        """
        return PublicationCreated.model_validate(
            self._call(
                "POST",
                f"/api/v1/templates/{_segment(template_id)}/publications",
                body=_body(PublicationCreate, body),
            )
        )

    def export_workspace(self) -> WorkspaceExport:
        """Read all data of the workspace, and the paths of its media files.

        It needs the role admin and costs no credits. The command `popster
        export` writes the data and the files to a folder.

        `GET /api/v1/workspace/export`
        """
        return WorkspaceExport.model_validate(
            self._call("GET", "/api/v1/workspace/export")
        )
