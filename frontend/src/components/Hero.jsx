import { motion } from 'framer-motion'
import styles from './Hero.module.css'

const chips = ['spaCy NER', 'TF-IDF Cosine', 'BERT Embeddings', 'NDCG Evaluation', 'Flask API', 'React + Vite']

export default function Hero() {
  return (
    <section className={styles.hero}>
      {/* Animated glow blobs */}
      <div className={styles.blob1} />
      <div className={styles.blob2} />

      <div className="container">
        <motion.div
          className={styles.content}
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, ease: 'easeOut' }}
        >
          <motion.span
            className={styles.eyebrow}
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.1 }}
          >
            🔬 Research System
          </motion.span>

          <h1 className={styles.title}>
            AI-Powered<br />
            <span className="gradient-text">Resume Intelligence</span>
          </h1>

          <p className={styles.subtitle}>
            Parse resumes · Extract named entities · Score &amp; rank candidates<br />
            using NLP, custom spaCy NER, TF-IDF, and weighted relevance scoring.
          </p>

          <div className={styles.chips}>
            {chips.map((c, i) => (
              <motion.span
                key={c}
                className={styles.chip}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 + i * 0.07 }}
              >
                {c}
              </motion.span>
            ))}
          </div>

          <div className={styles.actions}>
            <a href="#analyze" className={styles.btnPrimary}>Start Analysing →</a>
            <a href="#rank"    className={styles.btnGhost}>Rank Candidates</a>
          </div>
        </motion.div>
      </div>
    </section>
  )
}
