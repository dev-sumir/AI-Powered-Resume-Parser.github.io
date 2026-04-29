import styles from './Footer.module.css'

export default function Footer() {
  return (
    <footer className={styles.footer}>
      <div className="container">
        <div className={styles.inner}>
          <span className={styles.logo}>⚡ ResumeAI</span>
          <p className={styles.copy}>
            Research System &nbsp;·&nbsp; spaCy · scikit-learn · Flask · React + Vite
          </p>
          <div className={styles.stack}>
            {['Python', 'Flask', 'React', 'Vite', 'spaCy', 'NLTK'].map(t => (
              <span key={t} className={styles.tag}>{t}</span>
            ))}
          </div>
        </div>
      </div>
    </footer>
  )
}
