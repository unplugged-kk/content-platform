import React, { useEffect, useState } from 'react';
import { api } from './api';

type Tab =
  | 'overview'
  | 'ideas'
  | 'studio'
  | 'runs'
  | 'approvals'
  | 'analytics'
  | 'skills'
  | 'integrations';

export function App() {
  const [tab, setTab] = useState<Tab>('overview');
  const [overview, setOverview] = useState<any>(null);
  const [ideas, setIdeas] = useState<any[]>([]);
  const [selectedIdeaId, setSelectedIdeaId] = useState<string | null>(null);
  const [studio, setStudio] = useState<any>(null);
  const [workflows, setWorkflows] = useState<any[]>([]);
  const [queue, setQueue] = useState<any[]>([]);
  const [analytics, setAnalytics] = useState<any>(null);
  const [integrations, setIntegrations] = useState<any>(null);
  const [skills, setSkills] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  // New idea form
  const [title, setTitle] = useState('');
  const [rawInput, setRawInput] = useState('');

  async function refreshAll() {
    try {
      const [ov, idList, wf, q, an, ig, sk] = await Promise.all([
        api.getOverview(),
        api.listIdeas(),
        api.listWorkflows(),
        api.getApprovalQueue(),
        api.getAnalyticsSummary(),
        api.getIntegrations(),
        api.getSkills(),
      ]);
      setOverview(ov);
      setIdeas(idList);
      setWorkflows(wf);
      setQueue(q);
      setAnalytics(an);
      setIntegrations(ig);
      setSkills(sk);
      if (selectedIdeaId) {
        setStudio(await api.getStudio(selectedIdeaId));
      }
    } catch (err: any) {
      setNotice(err.message);
    }
  }

  useEffect(() => {
    refreshAll();
  }, []);

  async function handleCreateAndRun(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim() || !rawInput.trim()) return;
    setBusy(true);
    setNotice(null);
    try {
      let wsList = await api.listWorkspaces();
      let ws = wsList[0];
      if (!ws) {
        ws = await api.createWorkspace('Default Studio', 'default-studio');
      }
      const idea = await api.createIdea({
        workspace_id: ws.id,
        title: title.trim(),
        raw_input: rawInput.trim(),
        source_type: 'idea',
        target_platform: 'instagram',
        target_duration_sec: 30,
      });
      await api.runPipeline(idea.id, 'ffmpeg');
      setTitle('');
      setRawInput('');
      setSelectedIdeaId(idea.id);
      setStudio(await api.getStudio(idea.id));
      await refreshAll();
      setTab('studio');
      setNotice(`Produced vertical Reel for "${idea.title}" and queued for human approval.`);
    } catch (err: any) {
      setNotice(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function openStudio(ideaId: string) {
    setSelectedIdeaId(ideaId);
    setStudio(await api.getStudio(ideaId));
    setTab('studio');
  }

  async function handleApprove(item: any) {
    if (!item.render) return;
    setBusy(true);
    try {
      const apr = await api.submitApproval(item.idea.id, {
        target_type: 'final_publish',
        target_id: item.render.id,
        content_digest: item.render.artifact_digest,
        decision: 'APPROVED',
        actor: 'creator-studio-user',
        note: 'Reviewed video, caption, and QA checks in Creator Studio.',
      });
      await api.publishReel(item.idea.id, {
        render_id: item.render.id,
        caption_id: item.caption?.id ?? null,
        approval_id: apr.id,
        platform: 'instagram',
        idempotency_key: `pub_${item.render.id}`,
        dry_run: true,
      });
      setNotice(`Approved & dry-run published "${item.idea.title}".`);
      await refreshAll();
    } catch (err: any) {
      setNotice(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">REEL FACTORY</div>
        {(
          [
            ['overview', 'Overview'],
            ['ideas', 'Ideas & Intake'],
            ['studio', 'Creator Studio'],
            ['runs', 'Production Runs'],
            ['approvals', `Approval Queue (${queue.length})`],
            ['analytics', 'Analytics & Learning'],
            ['skills', 'Skills'],
            ['integrations', 'CEH & Integrations'],
          ] as [Tab, string][]
        ).map(([id, label]) => (
          <button
            key={id}
            className={`nav-btn ${tab === id ? 'active' : ''}`}
            onClick={() => setTab(id)}
          >
            {label}
          </button>
        ))}
      </aside>

      <main className="main">
        <div className="header">
          <h1 style={{ margin: 0, fontSize: 22 }}>Creator Studio</h1>
          <button className="btn secondary" onClick={refreshAll} disabled={busy}>
            Refresh
          </button>
        </div>

        {notice && (
          <div className="card" style={{ borderColor: '#0284c7', background: '#0c2742' }}>
            {notice}
          </div>
        )}

        {tab === 'overview' && overview && (
          <>
            <div className="grid-4">
              <div className="card">
                <div className="stat-label">Ideas</div>
                <div className="stat-val">{overview.counts.total_ideas}</div>
              </div>
              <div className="card">
                <div className="stat-label">Ready for Review</div>
                <div className="stat-val">{overview.counts.ready_for_review}</div>
              </div>
              <div className="card">
                <div className="stat-label">Production Runs</div>
                <div className="stat-val">{overview.counts.total_runs}</div>
              </div>
              <div className="card">
                <div className="stat-label">CEH Mode</div>
                <div style={{ marginTop: 10 }}>
                  <span className="badge">{overview.ceh_status.mode}</span>
                </div>
              </div>
            </div>
            <div className="card">
              <h3 style={{ marginTop: 0 }}>Recent Ideas</h3>
              {ideas.length === 0 ? (
                <p style={{ color: 'var(--muted)' }}>
                  No ideas yet. Go to <strong>Ideas & Intake</strong> to produce your first vertical Reel.
                </p>
              ) : (
                ideas.map((idea) => (
                  <div key={idea.id} className="row" style={{ justifyContent: 'space-between', padding: '10px 0', borderBottom: '1px solid var(--border)' }}>
                    <div>
                      <strong>{idea.title}</strong>
                      <div style={{ fontSize: 12, color: 'var(--muted)' }}>{idea.status} · {idea.target_platform}</div>
                    </div>
                    <button className="btn secondary" onClick={() => openStudio(idea.id)}>
                      Open Studio
                    </button>
                  </div>
                ))
              )}
            </div>
          </>
        )}

        {tab === 'ideas' && (
          <div className="card">
            <h3 style={{ marginTop: 0 }}>New Reel Idea &rarr; End-to-End Production</h3>
            <form onSubmit={handleCreateAndRun}>
              <label>Idea Title</label>
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Why 90% of AI coding workflows fail in production"
                required
              />
              <label>Raw Input / Notes / Key Points</label>
              <textarea
                rows={4}
                value={rawInput}
                onChange={(e) => setRawInput(e.target.value)}
                placeholder="Write a rough idea, thesis, or bullet points..."
                required
              />
              <button className="btn" type="submit" disabled={busy}>
                {busy ? 'Producing Reel (FFmpeg + QA)...' : 'Create Idea & Run Full Pipeline'}
              </button>
            </form>
          </div>
        )}

        {tab === 'studio' && (
          !studio ? (
            <div className="card">Select an idea from Overview or create one in Ideas & Intake.</div>
          ) : (
            <div className="split">
              <div>
                <div className="card">
                  <h3 style={{ marginTop: 0 }}>{studio.idea.title}</h3>
                  <span className="badge">{studio.idea.status}</span>
                  <h4>Hook Variants (Diagnostic Rubric)</h4>
                  {studio.hooks.map((h: any) => (
                    <div key={h.id} style={{ padding: 10, border: '1px solid var(--border)', borderRadius: 8, marginBottom: 8 }}>
                      <div className="row" style={{ justifyContent: 'space-between' }}>
                        <strong>{h.pattern}</strong>
                        <span className="badge">{h.diagnostic_score}/100</span>
                      </div>
                      <p style={{ margin: '6px 0' }}>{h.text}</p>
                      {h.weaknesses?.length > 0 && (
                        <small style={{ color: 'var(--warn)' }}>Weaknesses: {h.weaknesses.join('; ')}</small>
                      )}
                    </div>
                  ))}
                </div>
                {studio.scripts[0] && (
                  <div className="card">
                    <h4 style={{ marginTop: 0 }}>Script v{studio.scripts[0].version}</h4>
                    <p>{studio.scripts[0].full_narration}</p>
                    <small style={{ color: 'var(--muted)' }}>
                      Digest: {studio.scripts[0].content_digest.slice(0, 16)}... · Est. {studio.scripts[0].estimated_duration_sec}s
                    </small>
                  </div>
                )}
              </div>
              <div>
                {studio.renders[0] && (
                  <div className="card">
                    <h4 style={{ marginTop: 0 }}>Vertical Render Preview ({studio.renders[0].width}x{studio.renders[0].height})</h4>
                    <video controls src={`/api/v1/renders/${studio.renders[0].id}/preview`} />
                    <div style={{ marginTop: 8, fontSize: 12, color: 'var(--muted)' }}>
                      Renderer: {studio.renders[0].renderer} · Duration: {studio.renders[0].duration_sec}s
                    </div>
                  </div>
                )}
                {studio.quality_reports[0] && (
                  <div className="card">
                    <h4 style={{ marginTop: 0 }}>
                      Independent QA:{' '}
                      <span className={`badge ${studio.quality_reports[0].overall_status.toLowerCase()}`}>
                        {studio.quality_reports[0].overall_status}
                      </span>
                    </h4>
                    {studio.quality_reports[0].checks.map((c: any) => (
                      <div key={c.check_id} className="row" style={{ justifyContent: 'space-between', padding: '4px 0', fontSize: 13 }}>
                        <span>{c.check_id}</span>
                        <span className={`badge ${c.status.toLowerCase()}`}>{c.status}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )
        )}

        {tab === 'runs' && (
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Production Runs</h3>
            {workflows.map((wf) => (
              <div key={wf.run.id} style={{ borderBottom: '1px solid var(--border)', paddingBottom: 14, marginBottom: 14 }}>
                <div className="row" style={{ justifyContent: 'space-between' }}>
                  <strong>{wf.run.id}</strong>
                  <span className="badge">{wf.run.status}</span>
                </div>
                <div className="row" style={{ marginTop: 8 }}>
                  {wf.stages.map((s: any) => (
                    <span key={s.id} className={`badge ${s.status === 'SUCCEEDED' ? 'pass' : s.status === 'FAILED' ? 'fail' : 'warn'}`}>
                      {s.stage_name}: {s.status}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}

        {tab === 'approvals' && (
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Approval Queue (Version-Bound)</h3>
            {queue.length === 0 ? (
              <p style={{ color: 'var(--muted)' }}>No reels awaiting approval.</p>
            ) : (
              queue.map((item) => (
                <div key={item.idea.id} style={{ border: '1px solid var(--border)', borderRadius: 10, padding: 14, marginBottom: 12 }}>
                  <div className="row" style={{ justifyContent: 'space-between' }}>
                    <strong>{item.idea.title}</strong>
                    <span className={`badge ${item.quality_report?.blocks_approval ? 'fail' : 'pass'}`}>
                      QA: {item.quality_report?.overall_status ?? 'MISSING'}
                    </span>
                  </div>
                  <p style={{ fontSize: 13, color: 'var(--muted)' }}>
                    Caption preview (125 chars): {item.caption?.preview_first_125 ?? 'None'}
                  </p>
                  <button
                    className="btn"
                    disabled={busy || !item.render || item.quality_report?.blocks_approval}
                    onClick={() => handleApprove(item)}
                  >
                    Approve Exact Version & Dry-Run Publish
                  </button>
                </div>
              ))
            )}
          </div>
        )}

        {tab === 'analytics' && analytics && (
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Observed Analytics & Learning</h3>
            <p style={{ color: 'var(--muted)', fontSize: 13 }}>
              Only <code>OBSERVED</code> snapshots update baselines. Fabricated values are never labeled observed.
            </p>
            <pre>{JSON.stringify(analytics, null, 2)}</pre>
          </div>
        )}

        {tab === 'skills' && skills && (
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Modular Reel Factory Skills</h3>
            {skills.skills?.map((s: any) => (
              <div key={s.name} style={{ padding: '10px 0', borderBottom: '1px solid var(--border)' }}>
                <strong>{s.name}</strong> <span className="badge">v{s.version}</span>{' '}
                <span className="badge">{s.licence}</span>
                <div style={{ fontSize: 13, color: 'var(--muted)', marginTop: 4 }}>{s.description}</div>
              </div>
            ))}
          </div>
        )}

        {tab === 'integrations' && integrations && (
          <div className="card">
            <h3 style={{ marginTop: 0 }}>CEH & Ecosystem Integration Status</h3>
            <pre>{JSON.stringify(integrations, null, 2)}</pre>
          </div>
        )}
      </main>
    </div>
  );
}
