import { useState, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import {
  useQuery,
  useMutation,
  useQueryClient,
  useInfiniteQuery,
} from "@tanstack/react-query";
import { request, json } from "./api";
import { Heading, Form, field, ErrorNotice, Loading } from "./ui";
import { useChannelLive } from "./useChannelLive";
import "./discussion.css";
import "./styles/collaboration-premium.css";

interface Props {
  workspaceId: string;
  accessToken: string;
}
interface Channel {
  id: string;
  name: string;
  private: boolean;
  can_manage: boolean;
  can_recover: boolean;
  unread: number;
}
interface Msg {
  id: number;
  body: string;
  author: string;
  created_at: string;
  edited: boolean;
  can_edit: boolean;
  can_delete: boolean;
}
interface Notice {
  id: number;
  seen: boolean;
  summary: string;
}
interface Inbox {
  items: Notice[];
  unread: number;
  enabled: boolean;
}

export function CollaborationPanel(props: Props) {
  return <Discussions key={props.workspaceId} {...props} />;
}
function Discussions({ workspaceId, accessToken }: Props) {
  const base = "/workspaces/" + workspaceId;
  const key = ["discussion", workspaceId, accessToken];
  const cache = useQueryClient();
  const [params] = useSearchParams();
  const [selected, setSelected] = useState(params.get("channel") ?? "");
  useEffect(() => {
    setSelected(params.get("channel") ?? "");
  }, [params]);
  const channels = useQuery({
    queryKey: [...key, "channels"],
    queryFn: ({ signal }) =>
      request<Channel[]>(base + "/channels", { signal }, accessToken),
    refetchInterval: 30000,
  });
  const inbox = useQuery({
    queryKey: [...key, "notices"],
    queryFn: ({ signal }) =>
      request<Inbox>(base + "/notifications", { signal }, accessToken),
    refetchInterval: 30000,
  });
  const events = useQuery({
    queryKey: [...key, "activity"],
    queryFn: ({ signal }) =>
      request<{ id: number; summary: string }[]>(
        base + "/activity",
        { signal },
        accessToken,
      ),
  });
  const members = useQuery({
    queryKey: [...key, "members"],
    queryFn: ({ signal }) =>
      request<{ id: string; name: string }[]>(
        base + "/members",
        { signal },
        accessToken,
      ),
  });
  const projects = useQuery({
    queryKey: [...key, "projects"],
    queryFn: ({ signal }) =>
      request<{ id: string; name: string }[]>(
        base + "/projects",
        { signal },
        accessToken,
      ),
  });
  // Keep an explicitly selected conversation unavailable after access changes.
  // Falling back to a public channel can hide the revocation state while its
  // socket and the channel list refresh at different times.
  const channel = selected
    ? channels.data?.find((c) => c.id === selected)
    : channels.data?.[0];
  const write = async <T,>(path: string, options: RequestInit) => {
    const result = await request<T>(base + path, options, accessToken);
    await cache.invalidateQueries({ queryKey: key });
    return result;
  };
  const noticeAction = useMutation({
    mutationFn: ({ path, options }: { path: string; options: RequestInit }) =>
      write(path, options),
  });
  return (
    <section className="discussions">
      <Heading section="Workspace" title="Collaboration" />
      <div className="discussion-grid collaboration-workspace-grid">
        <section className="discussion-card channel-sidebar" aria-label="Channel navigation">
          <h2>Channels</h2>
          {channels.isLoading && <Loading />}
          {channels.error && <ErrorNotice error={channels.error} />}
          {channels.data?.map((c) => (
          <button className="channel-nav-item"
              key={c.id}
              aria-pressed={c.id === channel?.id}
              onClick={() => setSelected(c.id)}
            >
              # {c.name}{c.private ? " · private" : ""}{c.unread > 0 ? ` · ${c.unread} unread` : ""}
            </button>
          ))}
          <details>
            <summary>New channel</summary>
            <Form
              submit="Create channel"
              onSave={async (data) => {
                const created = await write<Channel>(
                  "/channels",
                  json("POST", {
                    name: field(data, "name"),
                    project_id: field(data, "project") || null,
                    private: data.has("private"),
                  }),
                );
                setSelected(created.id);
              }}
            >
              <label>
                Channel name
                <input name="name" required maxLength={60} />
              </label>
              <label>
                <input type="checkbox" name="private" />
                Private channel (only explicitly granted workspace members)
              </label>
              <label>
                Scope
                <select name="project">
                  <option value="">Workspace</option>
                  {projects.data?.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </select>
              </label>
            </Form>
          </details>
        </section>
        <div className="discussion-card channel-thread-card">
          {channel ? (
            <Thread
              key={channel.id}
              {...{
                workspaceId,
                accessToken,
                channel,
                write,
                members: members.data ?? [],
              }}
            />
          ) : selected && channels.data ? (
            <ChannelUnavailable />
          ) : channels.isLoading ? (
            <Loading />
          ) : (
            <p>Create a channel to start a discussion.</p>
          )}
        </div>
      </div>
      <div className="discussion-grid discussion-bottom-grid">
        <section className="discussion-card inbox-card">
          <h2>
            Notifications{" "}
            {inbox.data && <small>({inbox.data.unread} unread)</small>}
          </h2>
          {inbox.error && <ErrorNotice error={inbox.error} />}
          {inbox.data && (
            <>
              <label>
                <input
                  type="checkbox"
                  checked={inbox.data.enabled}
                  disabled={noticeAction.isPending}
                  onChange={(e) =>
                    noticeAction.mutate({
                      path: "/notifications/preferences",
                      options: json("PUT", { enabled: e.target.checked }),
                    })
                  }
                />{" "}
                Receive notifications
              </label>
              {inbox.data.items.length === 0 && <p>Your inbox is empty.</p>}
              {inbox.data.unread > 0 && (
                <button
                  onClick={() =>
                    noticeAction.mutate({
                      path: "/notifications/read",
                      options: json("POST"),
                    })
                  }
                >
                  Mark all read
                </button>
              )}
              <ul>
                {inbox.data.items.map((n) => (
                  <li key={n.id}>
                    {n.summary}{" "}
                    {!n.seen && (
                      <button
                        onClick={() =>
                          noticeAction.mutate({
                            path: "/notifications/read?notice_id=" + n.id,
                            options: json("POST"),
                          })
                        }
                      >
                        Mark read
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            </>
          )}
          {noticeAction.error && <ErrorNotice error={noticeAction.error} />}
        </section>
        <section className="discussion-card activity-card">
          <h2>Recent activity</h2>
          {events.error && <ErrorNotice error={events.error} />}
          <ul>
            {events.data?.slice(0, 10).map((e) => (
              <li key={e.id}>{e.summary}</li>
            ))}
          </ul>
          {!events.data?.length && <p>No activity yet.</p>}
        </section>
      </div>
    </section>
  );
}
function ChannelUnavailable() {
  return <section className="channel-unavailable">
    <h2>Conversation unavailable</h2>
    <p role="status">Session expired or access revoked</p>
    <p>Choose an available channel to continue.</p>
  </section>;
}
interface ThreadProps extends Props {
  channel: Channel;
  members: { id: string; name: string }[];
  write: <T>(path: string, options: RequestInit) => Promise<T>;
}
function Thread({
  workspaceId,
  accessToken,
  channel,
  members,
  write,
}: ThreadProps) {
  const path = "/channels/" + channel.id + "/messages";
  const live = useChannelLive(workspaceId, channel.id, accessToken);
  const [editing, setEditing] = useState<number | null>(null);
  const history = useInfiniteQuery({
    queryKey: ["discussion", workspaceId, accessToken, channel.id, "messages"],
    initialPageParam: 0,
    queryFn: ({ pageParam, signal }) =>
      request<Msg[]>(
        "/workspaces/" +
          workspaceId +
          path +
          (pageParam ? "?before=" + pageParam : ""),
        { signal },
        accessToken,
      ),
    getNextPageParam: (page) => (page.length === 50 ? page[0].id : undefined),
  });
  const remove = useMutation({
    mutationFn: (id: number) => write(path + "/" + id, json("DELETE")),
  });
  const latestDisplayed = history.data?.pages[0].at(-1)?.id;
  const markRead = useMutation({
    mutationFn: () => write("/channels/"+channel.id+"/read", json("POST", {message_id:latestDisplayed ?? 0})),
  });
  if (live.status === 'Session expired or access revoked')
    return <ChannelUnavailable />;
  return (
    <section className="channel-thread" aria-label={channel.name + " conversation"}>
      <header className="channel-thread-header">
      <h2 className="channel-thread-title"># {channel.name}{channel.private ? " · private" : ""}</h2>
      {channel.private && <ChannelMembers {...{workspaceId, accessToken, channel, members, write}} />}
      </header>
      <small className="channel-connection-status" role="status">
        {live.status}
        {live.online.length > 0 && " · Online: " + live.online.join(", ")}
      </small>
      {history.error && <ErrorNotice error={history.error} />}
      <button disabled={!latestDisplayed || markRead.isPending || history.isFetching}
        onClick={() => markRead.mutate()}>Mark displayed messages read</button>
      {markRead.error && <ErrorNotice error={markRead.error} />}
      {markRead.isSuccess && <p role="status">Displayed messages marked read.</p>}
      {history.hasNextPage && (
        <button
          disabled={history.isFetchingNextPage}
          onClick={() => history.fetchNextPage()}
        >
          Load older messages
        </button>
      )}
      <ol className="message-list" aria-label="Messages">
        {history.data?.pages
          .slice()
          .reverse()
          .flat()
          .map((m) => (
        <li className="message-entry" key={m.id}>
              <strong>{m.author}</strong>{" "}
              <small>
                <time dateTime={m.created_at}>
                  {new Date(m.created_at).toLocaleString()}
                </time>{" "}
                {m.edited ? "(edited)" : ""}
              </small>
              {editing === m.id ? (
                <Form
                  submit="Save edit"
                  onSave={async (d) => {
                    await write(
                      path + "/" + m.id,
                      json("PATCH", { body: field(d, "body") }),
                    );
                    setEditing(null);
                  }}
                >
                  <label>
                    Edited message
                    <textarea
                      name="body"
                      defaultValue={m.body}
                      required
                      maxLength={4000}
                    />
                  </label>
                  <button type="button" onClick={() => setEditing(null)}>
                    Cancel
                  </button>
                </Form>
              ) : (
                <p>{m.body}</p>
              )}
              {m.can_edit && editing !== m.id && (
                <button onClick={() => setEditing(m.id)}>Edit</button>
              )}{" "}
              {m.can_delete && (
                <button
                  onClick={() => {
                    if (window.confirm("Delete this message?"))
                      remove.mutate(m.id);
                  }}
                >
                  Delete
                </button>
              )}
            </li>
          ))}
      </ol>
      {!history.isLoading && !history.data?.pages[0].length && (
        <p>No messages yet.</p>
      )}
      {remove.error && <ErrorNotice error={remove.error} />}
      <small aria-live="polite">
        {live.typing.length > 0 && live.typing.join(", ") + " typing…"}
      </small>
      <Form
        className="message-composer"
        submit="Send message"
        onSave={async (data) => {
          const member = field(data, "mention");
          await write(
            path,
            json("POST", {
              body: field(data, "body"),
              client_id: crypto.randomUUID(),
              mention_ids: member ? [member] : [],
            }),
          );
        }}
      >
        <label>
          Message
          <textarea
            name="body"
            required
            maxLength={4000}
            onInput={live.typingPulse}
          />
        </label>
        <label>
          Mention
          <select name="mention">
            <option value="">No mention</option>
            {members.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
              </option>
            ))}
          </select>
        </label>
      </Form>
    </section>
  );
}


function ChannelMembers({workspaceId, accessToken, channel, members, write}: ThreadProps) {
  const grants = useQuery({
    queryKey: ["discussion", workspaceId, accessToken, channel.id, "access"],
    queryFn: ({signal}) => request<{id: string; name: string; manager: boolean; can_receive_management: boolean}[]>(
      "/workspaces/"+workspaceId+"/channels/"+channel.id+"/members", {signal}, accessToken),
  });
  const change = useMutation({
    mutationFn: ({path, method}: {path: string; method: string}) =>
      write("/channels/"+channel.id+path, json(method)),
  });
  const recipients = grants.data?.filter(member => !member.manager && member.can_receive_management) ?? [];
  return <details><summary>Private channel access</summary>
    {grants.error && <ErrorNotice error={grants.error} />}
    <ul>{grants.data?.map(member => <li key={member.id}>{member.name}{member.manager && " · Manager"}{channel.can_manage && !member.manager &&
      <button disabled={change.isPending} onClick={() => {
        if (window.confirm("Remove this member's channel access?")) change.mutate({path:"/members/"+member.id,method:"DELETE"});
      }}>Remove channel access for {member.name}</button>}</li>)}</ul>
    {channel.can_recover && <Form submit="Recover channel management" onSave={async () => {
      await change.mutateAsync({path:"/manager/recover",method:"POST"});
    }}><p>There is no eligible manager. You can take over because you already have channel access.</p></Form>}
    {channel.can_manage && <Form submit="Grant channel access" onSave={async data => {
      await change.mutateAsync({path:"/members/"+field(data,"member"),method:"PUT"});
    }}><label>Workspace member<select name="member" required>
      <option value="">Select a member</option>
      {members.filter(member => !grants.data?.some(grant => grant.id === member.id)).map(member =>
        <option key={member.id} value={member.id}>{member.name}</option>)}
    </select></label></Form>}
    {channel.can_manage && recipients.length > 0 && <Form submit="Transfer channel management" onSave={async data => {
      if (window.confirm("Transfer channel management to this member?")) {
        await change.mutateAsync({path:"/manager/"+field(data,"manager"),method:"PUT"});
      }
    }}><label>New channel manager<select name="manager" required defaultValue="">
      <option value="">Select a granted member</option>
      {recipients.map(member => <option key={member.id} value={member.id}>{member.name}</option>)}
    </select></label></Form>}
    {change.error && <ErrorNotice error={change.error} />}
    <small>Privacy is fixed at creation. Workspace removal revokes channel access. Transferring management keeps existing access in place.</small>
  </details>;
}
