import { useState, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import axios from 'axios'
import toast from 'react-hot-toast'
import { motion, AnimatePresence } from 'framer-motion'
import s from './Shared.module.css'
import ScoreRing from './ScoreRing'
import ScoreBars from './ScoreBars'
import ProfileGrid from './ProfileGrid'

export default function AnalyzeSection() {
  const [file,       setFile]       = useState(null)
  const [jdText,     setJdText]     = useState('')
  const [skills,     setSkills]     = useState('')
  const [years,      setYears]      = useState('')
  const [edu,        setEdu]        = useState('bachelors')
  const [loading,    setLoading]    = useState(false)
  const [result,     setResult]     = useState(null)

  const onDrop = useCallback((accepted) => {
    if (accepted[0]) {
      setFile(accepted[0])
      setResult(null)
      toast.success(`Loaded: ${accepted[0].name}`)
    }
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'], 'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'], 'text/plain': ['.txt'] },
    maxFiles: 1,
  })

  const analyze = async () => {
    if (!file)    return toast.error('Please upload a resume file.')
    if (!jdText)  return toast.error('Please paste a job description.')

    setLoading(true)
    setResult(null)
    try {
      const form = new FormData()
      form.append('resume',             file)
      form.append('jd_text',            jdText)
      form.append('required_skills',    skills)
      form.append('required_years',     years || '0')
      form.append('required_education', edu)

      const { data } = await axios.post('/analyze', form)
      setResult(data)
      toast.success('Analysis complete!')
    } catch (err) {
      toast.error(err.response?.data?.error || 'Server error – is Flask running?')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className={s.sectionWrap} id="analyze">
      <div className="container">
        {/* Section header */}
        <div className={s.sectionHeader}>
          <div className={s.tag}>Features 1 – 4</div>
          <h2 className={s.sectionTitle}>Single Resume Analysis</h2>
          <p className={s.sectionSub}>Upload one resume and paste a job description to get a full match breakdown.</p>
        </div>

        <div className={s.twoCol}>
          {/* ── Left: Inputs ── */}
          <div className={s.card}>
            <p className={s.cardTitle}>📄 Resume &amp; Job Description</p>

            {/* Dropzone */}
            <div
              {...getRootProps()}
              className={`${s.dropzone} ${isDragActive ? s.dropzoneActive : ''}`}
            >
              <input {...getInputProps()} />
              <div className={s.dropIcon}>📂</div>
              <p className={s.dropText}>Drop PDF / DOCX / TXT here, or click to browse</p>
              <button type="button" className={s.browseBtn} onClick={e => e.stopPropagation()}>
                Browse File
              </button>
              {file && (
                <div className={s.fileBadge}>📎 {file.name}</div>
              )}
            </div>

            {/* JD textarea */}
            <div className={s.formGroup}>
              <label className={s.label}>Job Description</label>
              <textarea
                className={s.textarea}
                rows={6}
                placeholder="Paste the full job description here…"
                value={jdText}
                onChange={e => setJdText(e.target.value)}
              />
            </div>

            {/* Skills / Years / Edu */}
            <div className={s.threeCol}>
              <div className={s.formGroup}>
                <label className={s.label}>Required Skills <small style={{textTransform:'none',fontWeight:400}}>(comma separated)</small></label>
                <input className={s.input} placeholder="Python, SQL, ML…" value={skills} onChange={e => setSkills(e.target.value)} />
              </div>
              <div className={s.formGroup}>
                <label className={s.label}>Years Exp.</label>
                <input className={s.input} type="number" min="0" step="0.5" placeholder="3" value={years} onChange={e => setYears(e.target.value)} />
              </div>
              <div className={s.formGroup}>
                <label className={s.label}>Min. Education</label>
                <select className={s.select} value={edu} onChange={e => setEdu(e.target.value)}>
                  <option value="diploma">Diploma</option>
                  <option value="bachelors">Bachelors</option>
                  <option value="masters">Masters</option>
                  <option value="phd">PhD</option>
                </select>
              </div>
            </div>

            <button className={s.btnPrimary} onClick={analyze} disabled={loading}>
              {loading ? '⏳ Analysing…' : '🔍 Analyse Resume'}
            </button>
          </div>

          {/* ── Right: Results ── */}
          <AnimatePresence mode="wait">
            {loading ? (
              <motion.div key="loader" className={`${s.card} ${s.loaderCard}`}
                initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                <div className={s.spinner} />
                Parsing · Extracting entities · Scoring…
              </motion.div>
            ) : result ? (
              <motion.div key="result" className={s.card}
                initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4 }}>
                <p className={s.cardTitle}>📊 Match Results</p>
                <ProfileGrid profile={result.profile} metadata={result.metadata} />
                <div style={{ display: 'flex', gap: 24, alignItems: 'center', marginTop: 24, flexWrap: 'wrap' }}>
                  <ScoreRing score={result.scores.final_score} />
                  <ScoreBars scores={result.scores} />
                </div>
              </motion.div>
            ) : (
              <motion.div key="empty" className={`${s.card} ${s.loaderCard}`}
                initial={{ opacity: 0 }} animate={{ opacity: 0.6 }} exit={{ opacity: 0 }}>
                <span style={{ fontSize: '3rem' }}>📋</span>
                <p style={{ marginTop: 12 }}>Results will appear here</p>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </section>
  )
}
