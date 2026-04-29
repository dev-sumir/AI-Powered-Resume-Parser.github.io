import { motion } from 'framer-motion'
import styles from './RankTable.module.css'

function pct(v) { return `${Math.round((v || 0) * 100)}%` }

function ScoreChip({ score }) {
  const cls =
    score >= 0.70 ? styles.green :
    score >= 0.40 ? styles.orange : styles.red
  return <span className={`${styles.chip} ${cls}`}>{pct(score)}</span>
}

function MiniBar({ value, colour }) {
  return (
    <div className={styles.miniTrack}>
      <div className={styles.miniFill} style={{ width: pct(value), background: colour }} />
    </div>
  )
}

function RankBadge({ rank }) {
  const cls = rank === 1 ? styles.gold : rank === 2 ? styles.silver : rank === 3 ? styles.bronze : styles.plain
  return <span className={`${styles.badge} ${cls}`}>{rank}</span>
}

export default function RankTable({ candidates = [] }) {
  return (
    <div className={styles.wrap}>
      <h3 className={styles.heading}>
        🏆 Ranking Results — {candidates.length} Candidate{candidates.length !== 1 ? 's' : ''}
      </h3>
      <div className={styles.tableScroll}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th>#</th>
              <th>Candidate</th>
              <th>Final Score</th>
              <th>Cosine Sim.</th>
              <th>Skills</th>
              <th>Experience</th>
              <th>Education</th>
            </tr>
          </thead>
          <tbody>
            {candidates.map((c, i) => (
              <motion.tr
                key={c.filename}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.05 }}
              >
                <td><RankBadge rank={c.rank} /></td>
                <td>
                  <div className={styles.candidateName}>{c.name || '—'}</div>
                  <div className={styles.filename}>{c.filename}</div>
                </td>
                <td><ScoreChip score={c.final_score} /></td>
                <td>
                  <div className={styles.barCell}>
                    <MiniBar value={c.cosine_score} colour="linear-gradient(90deg,#6c63ff,#9b55f5)" />
                    <span>{pct(c.cosine_score)}</span>
                  </div>
                </td>
                <td>
                  <div className={styles.barCell}>
                    <MiniBar value={c.skills_score} colour="linear-gradient(90deg,#00d2c6,#00e8d6)" />
                    <span>{pct(c.skills_score)}</span>
                  </div>
                </td>
                <td>
                  <div className={styles.barCell}>
                    <MiniBar value={c.experience_score} colour="linear-gradient(90deg,#f5a623,#ffd000)" />
                    <span>{pct(c.experience_score)}</span>
                  </div>
                </td>
                <td>
                  <div className={styles.barCell}>
                    <MiniBar value={c.education_score} colour="linear-gradient(90deg,#ff6b6b,#ff8c8c)" />
                    <span>{pct(c.education_score)}</span>
                  </div>
                </td>
              </motion.tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
