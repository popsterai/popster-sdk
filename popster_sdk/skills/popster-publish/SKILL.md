---
name: popster-publish
description: Write, adapt, plan, upload, check and correct social media posts in Popster.ai, and put them in the review queue. Use for one post, a thread, a week of posts, a rejected post or a change of times.
---

# Prepare posts

A publication is one post for one or more channels. Each channel has a delivery, which can have its own text, media, options and time.

## Make a post

1. Read the `capabilities` and the `options_schema` of each target channel: `popster_list_channels`, or `popster channels CHANNEL_ID`. They have the limits of the text, the media and the options. For values that come from the network now, such as the privacy levels of TikTok, call `popster_read_channel_options`.
2. Look at the last posts with `popster_list_publications`, so that you do not repeat one.
3. Write for each network, not one text for all. Put the shared text in `text` and the differences in `overrides`, by channel ID.
4. Upload the files with `popster media upload FILE`, or with `popster_create_media_upload` and `popster_import_media`. If `popster media upload` stops without a connection, run it again within an hour: a large file continues. Give each picture an `alt_text` when the channel supports it.
5. Show the texts and the time to the user when they asked for a say in the draft. Else let the review queue do this.
6. Check the request with `popster_check_publication` and correct each problem that it names.
7. Use `popster_draft_publication` with a new `client_ref` to put the post in review. Reuse that reference when retrying a failed call. If `created` is false, the response is the existing post, even if you changed the request.
8. For a post in review, give the user the link https://app.popster.ai/posts/review.

With the command, one line does steps 4, 6 and 7:

```sh
popster post --channel CHANNEL_ID --text 'Fresh bread at seven.' --file bread.jpg --alt 'Three loaves on a wooden table' --at 2027-03-05T08:00:00+01:00
```

`popster post --json post.json` takes a complete request, with overrides, threads and options. `--check` skips post creation. Files given with `--file` are uploaded and kept in the Library even if the check fails. Reuse the returned media IDs in a JSON request.

If the last PUT loses its response, look up the ticket's `media_id` with `popster_read_media`. The command does this automatically. Use `popster posts --client-ref REF` to find a submission by its exact reference.

## Plan a week

1. Take the rhythm from `AGENTS.md`. Without one, propose it from what worked: see `popster-analytics`.
2. Read what is planned with `popster_list_publications` and `from`, `to`. Fill the gaps and keep the rest.
3. Agree on the subjects with the user in a short list with the day, the channel and the idea. Then make the posts.
4. Give each time with its zone. The zone of the workspace is in `popster_read_access`.

## Correct a post

- Rejected posts have the note of the user in `review`. List them with `stage: rejected`, correct what the note says, use `popster_replace_publication` with the `revision` that you read, then `popster_submit_publication`.
- Move a time with `popster_reschedule_publication`, or many with `popster_batch_reschedule`.
- For a failed post, read its error and tell the user the cause. A channel with a `status` other than `ok` needs an admin in **Settings > Channels**.
- When the user corrects the same thing twice, write the rule in `AGENTS.md`.

With **Review first**, you cannot release a post or change one that is sent. Tell the user what to do in the app instead.
