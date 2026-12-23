import { useState } from "react";
import { Link } from "react-router-dom";
import { base, type Context, useRead, useWrite } from "./workspaceData";
import { ErrorNotice, field, Form, Loading } from "./ui";

interface ConnectedRepo {
  id: string;
  slug: string;
  mode: string;
}

interface RepositorySnapshot extends ConnectedRepo {
  commits: { sha: string; title: string }[];
  pulls: { number: number; title: string }[];
}

interface Reference {
  id: string;
  repository: string;
  label: string;
  destination: string;
  external: boolean;
}

export function ProjectRepositories({ workspace, session, path, editable }: Context & { path: string; editable: boolean }) {
  const directPath = path + "/repositories";
  const direct = useRead<ConnectedRepo[]>(directPath, session);
  const issueLinks = useRead<ConnectedRepo[]>(path + "/repository-references", session);
  const write = useWrite(session);
  const directIds = new Set(direct.data?.map(repository => repository.id));
  const linkedIds = new Set(issueLinks.data?.map(repository => repository.id));
  const repositories = [
    ...(direct.data ?? []),
    ...(issueLinks.data ?? []).filter(repository => !directIds.has(repository.id)),
  ].sort((first, second) => first.slug.localeCompare(second.slug));
  return (
    <section className="project-surface project-repositories" aria-label="Project repositories">
      <header><h2>Project repositories</h2><Link to="/repositories">All repositories</Link></header>
      {direct.error && <ErrorNotice error={direct.error} retry={direct.refetch} />}
      {issueLinks.error && <ErrorNotice error={issueLinks.error} retry={issueLinks.refetch} />}
      {(direct.isPending || issueLinks.isPending) ? <Loading /> : repositories.length ? (
        <ul>
          {repositories.map(repo => (
            <li key={repo.id}>
              <Link to={"/repositories?repository=" + repo.id}>{repo.slug}</Link>
              {repo.mode === "fixture" && <span className="pill">Synthetic fixture</span>}
              {linkedIds.has(repo.id) && <span className="pill">Linked from issues</span>}
              {editable && directIds.has(repo.id) && (
                <Form submit={"Remove " + repo.slug + " from project"} onSave={() => write(directPath + "/" + repo.id, "DELETE")}>
                  <></>
                </Form>
              )}
            </li>
          ))}
        </ul>
      ) : !direct.error && !issueLinks.error && <p className="project-empty">No repositories associated with this project.</p>}
      {editable && direct.data && <AssociateRepository workspace={workspace} session={session} path={directPath} directIds={directIds} />}
    </section>
  );
}

function AssociateRepository({ workspace, session, path, directIds }: Context & { path: string; directIds: Set<string> }) {
  const [offset, setOffset] = useState(0);
  const connections = useRead<ConnectedRepo[]>(base(workspace) + "/github?offset=" + offset, session);
  const write = useWrite(session);
  if (connections.isPending) return <Loading />;
  if (connections.error) return <ErrorNotice error={connections.error} retry={connections.refetch} />;
  const available = connections.data.filter(repository => !directIds.has(repository.id));
  return (
    <>
      {available.length ? (
        <Form key={offset} submit="Associate repository" onSave={data => write(path + "/" + field(data, "repository"), "PUT")}>
          <label>Workspace repository
            <select name="repository" required defaultValue="">
              <option value="">Select a connected repository</option>
              {available.map(repo => <option key={repo.id} value={repo.id}>{repo.slug}</option>)}
            </select>
          </label>
        </Form>
      ) : <p className="project-empty">No additional workspace repositories on this page.</p>}
      {(offset > 0 || connections.data.length === 50) && (
        <nav className="toolbar" aria-label="Workspace repository pages">
          <button type="button" disabled={offset === 0} onClick={() => setOffset(offset - 50)}>Previous repositories</button>
          <button type="button" disabled={connections.data.length < 50} onClick={() => setOffset(offset + 50)}>Next repositories</button>
        </nav>
      )}
    </>
  );
}

export function IssueRepositoryReferences({
  workspace, session, url, editable,
}: Context & { url: string; editable: boolean }) {
  const path = url + "/repository-references";
  const references = useRead<Reference[]>(path, session);
  const repos = useRead<RepositorySnapshot[]>(base(workspace) + "/github", session);
  const write = useWrite(session);
  const [chosen, setChosen] = useState("");
  const repo = repos.data?.find(item => item.id === chosen);
  return (
    <section className="panel issue-dependencies issue-repositories" aria-label="Issue repository references">
      <h2>Commits and pull requests</h2>
      {references.isPending ? <Loading /> : references.error ? (
        <ErrorNotice error={references.error} retry={references.refetch} />
      ) : references.data.length ? (
        <ul>
          {references.data.map(link => (
            <li key={link.id}>
              {link.external ? <a href={link.destination}>{link.label}</a> : (
                <Link to={link.destination}>{link.label}</Link>
              )}
              <small>{link.repository}</small>
              {editable && <Form submit="Remove reference" onSave={() => write(path + "/" + link.id, "DELETE")}>
                <></>
              </Form>}
            </li>
          ))}
        </ul>
      ) : <p className="project-empty">No repository references linked.</p>}
      {editable && (
        <>
          {repos.isPending ? <Loading /> : repos.error ? (
            <ErrorNotice error={repos.error} retry={repos.refetch} />
          ) : repos.data.length ? (
            <label>Repository for this reference
              <select value={chosen} aria-label="Repository for this reference" onChange={event => setChosen(event.target.value)}>
                <option value="">Select a repository</option>
                {repos.data.map(item => <option value={item.id} key={item.id}>{item.slug}</option>)}
              </select>
            </label>
          ) : <p className="project-empty">Connect a repository before adding references.</p>}
          {repo && (
            <Form key={repo.id} submit="Link repository reference" onSave={values => {
              const [kind, reference] = field(values, "reference").split(":");
              return write(path, "POST", { repository_id: repo.id, kind, reference });
            }}>
              <label>Commit or pull request
                <select name="reference" aria-label="Commit or pull request" required defaultValue="">
                  <option value="">Choose a snapshot reference</option>
                  <optgroup label="Commits">
                    {repo.commits.map(commit => <option value={"commit:" + commit.sha} key={commit.sha}>
                      {commit.sha.slice(0, 7)} · {commit.title}
                    </option>)}
                  </optgroup>
                  <optgroup label="Pull requests">
                    {repo.pulls.map(pull => <option value={"pull:" + pull.number} key={pull.number}>
                      #{pull.number} · {pull.title}
                    </option>)}
                  </optgroup>
                </select>
              </label>
            </Form>
          )}
        </>
      )}
    </section>
  );
}
