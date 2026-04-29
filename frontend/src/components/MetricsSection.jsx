import s from './Shared.module.css'
import styles from './MetricsSection.module.css'

const commands = [
  { cmd: '# Run ALL evaluations (NER + Ranking)',  comment: true },
  { cmd: 'python run_evaluation.py --all' },
  { cmd: '' },
  { cmd: '# NER evaluation only',  comment: true },
  { cmd: 'python run_evaluation.py --ner' },
  { cmd: '' },
  { cmd: '# Ranking evaluation only',  comment: true },
  { cmd: 'python run_evaluation.py --ranking' },
  { cmd: '' },
  { cmd: '# Train custom NER model (30 epochs)',  comment: true },
  { cmd: 'python -m ner.trainer' },
]

const metrics = [
  { icon: '🎯', label: 'NER Precision',  desc: 'Per-entity type, weighted avg' },
  { icon: '📡', label: 'NER Recall',     desc: 'Token-level span matching' },
  { icon: '⚡', label: 'F1-Score',       desc: 'Harmonic mean of P & R' },
  { icon: '📈', label: 'NDCG@5 / @10',  desc: 'Ranking quality metric' },
  { icon: '🎖', label: 'Precision@5/10', desc: 'Top-K relevant candidates' },
]

export default function MetricsSection() {
  return (
    <section className={s.sectionWrap} id="metrics">
      <div className="container">
        <div className={s.sectionHeader}>
          <div className={s.tag}>Features 5 – 7</div>
          <h2 className={s.sectionTitle}>Research Metrics &amp; Evaluation</h2>
          <p className={s.sectionSub}>
            Run the evaluation suite from your terminal. Results auto-save to{' '}
            <code style={{ color: 'var(--accent2)', fontSize: '0.9em' }}>results/metrics.xlsx</code>
          </p>
        </div>

        <div className={styles.twoPanel}>
          {/* Commands card */}
          <div className={s.card}>
            <p className={s.cardTitle}>⌨️ Terminal Commands</p>
            <div className={styles.codeBlock}>
              {commands.map((line, i) =>
                line.comment ? (
                  <div key={i} className={styles.comment}>{line.cmd}</div>
                ) : line.cmd === '' ? (
                  <div key={i} style={{ height: 8 }} />
                ) : (
                  <div key={i} className={styles.codeLine}>
                    <span className={styles.prompt}>$</span>
                    <span className={styles.code}>{line.cmd}</span>
                  </div>
                )
              )}
            </div>
          </div>

          {/* Metrics card */}
          <div className={s.card}>
            <p className={s.cardTitle}>📊 Computed Metrics</p>
            <div className={styles.metricList}>
              {metrics.map(m => (
                <div key={m.label} className={styles.metricItem}>
                  <span className={styles.metricIcon}>{m.icon}</span>
                  <div>
                    <div className={styles.metricLabel}>{m.label}</div>
                    <div className={styles.metricDesc}>{m.desc}</div>
                  </div>
                </div>
              ))}
            </div>

            <div className={styles.outputNote}>
              <span className={styles.noteDot} />
              Results saved to <strong>results/metrics.xlsx</strong><br />
              Two sheets: <code>NER_Results</code> &amp; <code>Ranking_Results</code>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
