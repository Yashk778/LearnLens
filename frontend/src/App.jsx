import { useState } from 'react'

import ReactMarkdown from 'react-markdown'



import remarkGfm from 'remark-gfm'

import './App.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

function App() {

  const [sidebarOpen, setSidebarOpen] = useState(true)

  const [learnerId] = useState(() => {

    const saved = localStorage.getItem('learnlens_learner_id')

    if (saved) return saved

    const id = `learner_${Math.random().toString(36).slice(2, 10)}`

    localStorage.setItem('learnlens_learner_id', id)

    return id

  })

  const [learningGoal, setLearningGoal] = useState('')

  const [learningMode, setLearningMode] = useState('personalized')

  const [knowledgeScope, setKnowledgeScope] = useState('built_in')



  const [materialFile, setMaterialFile] = useState(null)

  const [youtubeUrl, setYoutubeUrl] = useState('')

  const [materialStatus, setMaterialStatus] = useState(null)

  const [materialBusy, setMaterialBusy] = useState(false)

  const [selectedSourceId, setSelectedSourceId] = useState('')



  const [sessionId, setSessionId] = useState('')

  const [state, setState] = useState({})

  const [interrupt, setInterrupt] = useState(null)

  const [answers, setAnswers] = useState({})

  const [reviewFeedback, setReviewFeedback] = useState('')

  const [loading, setLoading] = useState(false)

  const [error, setError] = useState('')

  const [view, setView] = useState('learn')
  const [pathReady, setPathReady] = useState(false)
  const [lessonStarted, setLessonStarted] = useState(false)

  const profile = state.profile

  const learningPath = state.learning_path

  const topicItems = learningPath?.items || []

  const currentTopic = topicItems[state.current_topic_index]

  const teaching = state.teaching_result

  const verification = state.verification_result

  const quiz = state.quiz

  const evaluation = state.evaluation

  async function apiRequest(path, body) {

  const response = await fetch(`${API_URL}${path}`, {

    method: 'POST',

    headers: { 'Content-Type': 'application/json' },

    body: JSON.stringify(body),

  })



  const data = await response.json()



  if (!response.ok) {

    const detail = data?.detail



    if (typeof detail === 'string') {

      throw new Error(detail)

    }



    if (detail && typeof detail === 'object') {

      throw new Error(JSON.stringify(detail, null, 2))

    }



    throw new Error(

      `Request failed with status ${response.status}.`

    )

  }



  return data

}

  async function fetchMaterialStatus() {

  try {

    const response = await fetch(

      `${API_URL}/api/materials/status?learner_id=${encodeURIComponent(learnerId)}`

    )

    const data = await response.json()

    if (!response.ok) {

      throw new Error(data.detail || 'Could not check uploaded materials.')

    }

    setMaterialStatus(data)

    return data

  } catch (err) {

    setMaterialStatus(null)

    setError(err.message || 'Could not connect to the materials API.')

    return null

  }

}



async function uploadMaterial(event) {

  event.preventDefault()



  if (!materialFile) {

    setError('Choose a PDF or TXT file first.')

    return

  }



  setMaterialBusy(true)

  setError('')



  try {

    const formData = new FormData()

    formData.append('learner_id', learnerId)

    formData.append('file', materialFile)



    const response = await fetch(`${API_URL}/api/materials/upload`, {

      method: 'POST',

      body: formData,

    })



    const data = await response.json()



    if (!response.ok) {

      throw new Error(data.detail || 'File upload failed.')

    }



    setMaterialFile(null)



    // Automatically select the material that was just uploaded

    if (data.source_id) {

      setSelectedSourceId(data.source_id)

    }



    await fetchMaterialStatus()

  } catch (err) {

    setError(err.message || 'Could not upload your material.')

  } finally {

    setMaterialBusy(false)

  }

}



async function importYouTube(event) {

  event.preventDefault()



  if (!youtubeUrl.trim()) {

    setError('Enter a YouTube video URL.')

    return

  }



  setMaterialBusy(true)

  setError('')



  try {

    const response = await fetch(`${API_URL}/api/materials/youtube`, {

      method: 'POST',

      headers: { 'Content-Type': 'application/json' },

      body: JSON.stringify({

        learner_id: learnerId,

        url: youtubeUrl.trim(),

      }),

    })



    const data = await response.json()



    if (!response.ok) {

      throw new Error(data.detail || 'YouTube import failed.')

    }



    setYoutubeUrl('')



    // Automatically select the material that was just imported

    if (data.source_id) {

      setSelectedSourceId(data.source_id)

    }



    await fetchMaterialStatus()

  } catch (err) {

    setError(err.message || 'Could not import the YouTube transcript.')

  } finally {

    setMaterialBusy(false)

  }

}

function applyResponse(data, options = {}) {

  const nextState = data.state || {}
  const nextInterrupt = data.interrupts?.[0] || null

  setSessionId(data.session_id || '')
  setState(nextState)
  setInterrupt(nextInterrupt)
  setAnswers({})
  setReviewFeedback('')
  setError('')
  setView('learn')


  if (options.showPathReview && nextState.profile && nextState.learning_path) {
    setPathReady(true)
    setLessonStarted(false)
  } else {
    setPathReady(false)
    setLessonStarted(false)
  }

}



async function startLearning(event) {

  event.preventDefault()



  if (!learningGoal.trim()) {

    setError('Enter a learning goal to get started.')

    return

  }



  // Check that student materials are ready before starting

if (knowledgeScope === 'student_material') {

  const status = await fetchMaterialStatus()



  if (!status?.has_material) {

    setError('Upload a PDF/TXT file or import a YouTube video first.')

    return

  }



  if (!selectedSourceId) {

    setError('Select the learning material you want to study.')

    return

  }



  const selectedSource = status.sources?.find(

    (source) => source.source_id === selectedSourceId

  )



  if (!selectedSource) {

    setError(

      'The selected learning material is no longer available. Refresh the material list and select it again.'

    )

    return

  }

}



  setLoading(true)

  setError('')



 try {

  const data = await apiRequest('/api/learn/start', {

    learner_id: learnerId,

    learning_goal: learningGoal.trim(),

    learning_mode: learningMode,

    knowledge_scope: knowledgeScope,

    source_id:

      knowledgeScope === 'student_material'

        ? selectedSourceId

        : null,

  })



  applyResponse(data, { showPathReview: true })

} catch (err) {

  setError(err.message || 'Could not connect to LearnLens.')

} finally {

  setLoading(false)

}

}



async function resumeLearning(resumeValue, options = {}) {

  if (!sessionId) {

    setError('Your learning session was not found. Please start again.')

    return

  }

    setLoading(true)

    setError('')

    try {

      const data = await apiRequest(

        `/api/learn/${sessionId}/resume`,

        { resume_value: resumeValue },

      )

      applyResponse(data, options)

    } catch (err) {

      setError(err.message || 'Could not continue the learning session.')

    } finally {

      setLoading(false)

    }

  }

  function updateAnswer(id, value) {

    setAnswers((previous) => ({ ...previous, [id]: value }))

  }



function submitDiagnostic(event) {

  event.preventDefault()



  const questions = interrupt?.questions || []



  const submission = questions.map((question) => ({

    question_id: question.id,

    answer: answers[question.id]?.trim() || '',

  }))



  resumeLearning(submission, { showPathReview: true })

}



  function submitQuiz(event) {

    event.preventDefault()

    const questions = interrupt?.questions || []

    const submission = questions

      .filter((question) => answers[question.id]?.trim())

      .map((question) => ({

        question_id: question.id,

        answer: answers[question.id].trim(),

      }))

    resumeLearning(submission)

  }

  function resetToHome() {

    setSessionId('')

    setState({})

    setInterrupt(null)

    setAnswers({})

    setError('')

    setView('learn')

  }

  function showTopic(topic) {

    return topic?.replace(/_/g, ' ') || 'Learning topic'

  }

 
function statusLabel(status) {
  const labels = {
    unknown: 'Not assessed',
    not_learned: 'Not learned',
    weak: 'Needs practice',
    moderate: 'Developing',
    strong: 'Strong',
    mastered: 'Mastered',
  }

  return labels[status] || status || 'Not assessed'
}

  function scorePercent(topic) {

    return Math.round((topic?.score || 0) * 100)

  }

  function renderHome() {

  return (

    <section className="welcome">

      <div className="eyebrow">A DIFFERENT WAY TO LEARN</div>



      <h1>

        Learn what you need.

        <br />

        <span>At your own pace.</span>

      </h1>



      <p className="intro">

        Your personal AI tutor understands what you know, identifies

        knowledge gaps, and builds a learning path around you.

      </p>



      <form className="setup-card" onSubmit={startLearning}>

        <div className="section-heading">

          <span className="step-number">01</span>

          <div>

            <h2>What do you want to learn?</h2>

            <p>

              Start with a subject, skill, or specific learning goal.

            </p>

          </div>

        </div>



        <label htmlFor="learning-goal">Your learning goal</label>



        <textarea

          id="learning-goal"

          rows={3}

          placeholder="e.g. Learn the fundamentals of Retrieval-Augmented Generation (RAG)"

          value={learningGoal}

          onChange={(event) => setLearningGoal(event.target.value)}

        />



        <div className="section-heading mode-heading">

          <span className="step-number">02</span>

          <div>

            <h2>Choose your learning mode</h2>

            <p>

              You can start with an assessment or jump straight in.

            </p>

          </div>

        </div>



        <div className="mode-options">

          <button

            type="button"

            className={`mode-card ${

              learningMode === 'personalized' ? 'selected' : ''

            }`}

            onClick={() => setLearningMode('personalized')}

          >

            <span className="mode-icon">◎</span>

            <span className="mode-title">Personalized</span>

            <span className="mode-description">

              Take a short diagnostic so your learning path matches your

              current knowledge.

            </span>

            <span className="mode-tag">

              Recommended for new topics

            </span>

          </button>



          <button

            type="button"

            className={`mode-card ${

              learningMode === 'direct' ? 'selected' : ''

            }`}

            onClick={() => setLearningMode('direct')}

          >

            <span className="mode-icon">↗</span>

            <span className="mode-title">Direct learning</span>

            <span className="mode-description">

              Skip the initial assessment and start learning immediately.

            </span>

            <span className="mode-tag">Learn right away</span>

          </button>

        </div>



        <label htmlFor="knowledge-scope">Learning materials</label>



        <select

          id="knowledge-scope"

          value={knowledgeScope}

          onChange={(event) => setKnowledgeScope(event.target.value)}

        >

          <option value="built_in">LearnLens knowledge base</option>

          <option value="student_material">

            My uploaded learning material

          </option>

        </select>



        {knowledgeScope === 'student_material' && (

          <div className="material-panel">

            <div className="section-heading">

              <span className="step-number">03</span>



              <div>

                <h2>Your learning materials</h2>

                <p>Upload notes or import a video's captions.</p>

              </div>

            </div>



            <div className="material-form">

              <label htmlFor="material-file">

                Upload PDF or TXT

              </label>



              <input

                id="material-file"

                type="file"

                accept=".pdf,.txt"

                onChange={(event) =>

                  setMaterialFile(event.target.files?.[0] || null)

                }

                disabled={materialBusy}

              />



              <button

                type="button"

                className="secondary-button"

                onClick={uploadMaterial}

                disabled={materialBusy || !materialFile}

              >

                Upload material

              </button>

            </div>



            <div className="material-form">

              <label htmlFor="youtube-url">

                Or import a YouTube video

              </label>



              <input

                id="youtube-url"

                type="url"

                placeholder="https://www.youtube.com/watch?v=..."

                value={youtubeUrl}

                onChange={(event) =>

                  setYoutubeUrl(event.target.value)

                }

                disabled={materialBusy}

              />



              <button

                type="button"

                className="secondary-button"

                onClick={importYouTube}

                disabled={materialBusy || !youtubeUrl.trim()}

              >

                Import transcript

              </button>

            </div>



            {materialBusy && (

              <p className="field-hint">

                Processing material. YouTube imports may take a little

                while.

              </p>

            )}



            <button

              type="button"

              className="secondary-button"

              onClick={fetchMaterialStatus}

              disabled={materialBusy}

            >

              Refresh material status

            </button>



            {materialStatus && (

              <div className="material-status">

                <strong>

                  {materialStatus.has_material

                    ? 'Your materials are ready'

                    : 'No materials indexed yet'}

                </strong>



                <p className="field-hint">

                  {materialStatus.sources?.length || 0}{' '}

                  learning material(s) available

                </p>



                {materialStatus.sources?.length > 0 && (

                  <div className="material-selection">

                    <label htmlFor="selected-source">

                      Select the material for this learning session

                    </label>



                    <select

                      id="selected-source"

                      value={selectedSourceId}

                      onChange={(event) =>

                        setSelectedSourceId(event.target.value)

                      }

                    >

                      <option value="">

                        Choose a learning material

                      </option>



                      {materialStatus.sources.map((source) => (

                        <option

                          key={source.source_id}

                          value={source.source_id}

                        >

                          {source.source_name || source.title}

                        </option>

                      ))}

                    </select>

                  </div>

                )}



                {materialStatus.sources?.length === 0 && (

                  <p className="field-hint">

                    Upload or import a learning material first.

                  </p>

                )}

              </div>

            )}

          </div>

        )}



        <button

          className="primary-button start-button"

          disabled={loading}

        >

          {loading

            ? 'Preparing your learning path...'

            : 'Start learning'}

          <span>→</span>

        </button>



        <p className="privacy-note">

          Your progress is associated with your learner profile.

        </p>

      </form>

    </section>

  )

}

function renderPathReview() {
  const mastery = profile?.topic_mastery || []
  const strengths = profile?.strengths || []
  const gaps = profile?.knowledge_gaps || []

  return (
    <section className="content-card">
      <div className="eyebrow">YOUR PERSONALIZED PLAN</div>
      <h1>Here is what you know — and what you should learn next.</h1>
      <p className="intro">
        LearnLens used your starting profile to build this learning path.
        Review it before the first lesson begins.
      </p>

      <h2 className="subheading">Your starting point</h2>
      {mastery.length > 0 ? (
        mastery.map((item) => (
          <div className="mastery-item" key={item.topic}>
            <div className="mastery-heading">
              <strong>{showTopic(item.topic)}</strong>
              <span>{statusLabel(item.status)}</span>
            </div>
            <div className="progress-track">
              <div className="progress-fill" style={{ width: `${scorePercent(item)}%` }} />
            </div>
            <div className="mastery-score">{scorePercent(item)}% assessed mastery</div>
          </div>
        ))
      ) : (
        <p className="muted">No topic mastery has been assessed yet.</p>
      )}

      {strengths.length > 0 && (
        <>
          <h2 className="subheading">What you already know</h2>
          <ul className="profile-list">
            {strengths.map((item, index) => <li key={index}>{item}</li>)}
          </ul>
        </>
      )}

      {gaps.length > 0 && (
        <>
          <h2 className="subheading">What needs attention</h2>
          <ul className="profile-list">
            {gaps.map((item, index) => <li key={index}>{item}</li>)}
          </ul>
        </>
      )}

      <h2 className="subheading">Your learning path</h2>
      {topicItems.map((item, index) => (
        <div className="path-item" key={`${item.topic}-${index}`}>
          <div className="path-number">{String(index + 1).padStart(2, '0')}</div>
          <div className="path-details">
            <strong>{showTopic(item.topic)}</strong>
            <p>{item.reason || 'Learn this topic as part of your goal.'}</p>
          </div>
          <span className="path-status">{statusLabel(item.status)}</span>
        </div>
      ))}

      <div className="lesson-actions">
        <button
          className="primary-button"
          onClick={() => {
            setPathReady(false)
            setLessonStarted(true)
          }}
          disabled={loading}
        >
          Start first lesson
          <span>→</span>
        </button>
      </div>
    </section>
  )
}

function renderDiagnostic() {

  const questions = interrupt?.questions || []



  return (

    <section className="content-card">

      <div className="eyebrow">YOUR STARTING POINT</div>



      <h1>Let's understand what you know.</h1>



      <p className="intro">

        Answer these questions as best you can. This helps LearnLens

        identify what you already understand and what needs attention.

      </p>



      <div className="progress-track">

        <div

          className="progress-fill"

          style={{

            width: `${

              questions.length

                ? (Object.keys(answers).filter(

                    (id) => answers[id]?.trim()

                  ).length /

                    questions.length) *

                  100

                : 0

            }%`,

          }}

        />

      </div>



      <p className="field-hint">

        {Object.keys(answers).filter(

          (id) => answers[id]?.trim()

        ).length}{' '}

        of {questions.length} answered

      </p>



      <form onSubmit={submitDiagnostic}>

        {questions.map((question, index) => (

          <div className="question-block" key={question.id}>

            <div className="question-number">

              QUESTION {String(index + 1).padStart(2, '0')}

            </div>



            <label htmlFor={`diagnostic-${question.id}`}>

              {question.question}

            </label>



            <textarea

              id={`diagnostic-${question.id}`}

              rows={3}

              placeholder="Write your answer..."

              value={answers[question.id] || ''}

              onChange={(event) =>

                updateAnswer(question.id, event.target.value)

              }

            />

          </div>

        ))}



        <button

          className="primary-button"

          disabled={loading}

        >

          {loading

            ? 'Building your profile...'

            : 'Build my learning path'}

          <span>→</span>

        </button>

      </form>

    </section>

  )

}



async function submitLessonReview(value) {

  if (!sessionId) {

    setError('No active learning session.')

    return

  }



  setLoading(true)

  setError('')



  try {

    const data = await apiRequest(

      `/api/learn/${sessionId}/resume`,

      {

        resume_value: value,

      }

    )



    applyResponse(data)

  } catch (err) {

    setError(err.message || 'Could not continue from the lesson review.')

  } finally {

    setLoading(false)

  }

}


function renderLessonReview()  {
  const lesson =
    interrupt?.lesson ||
    state?.verification_result?.lesson ||
    ''

  const topic =
    interrupt?.topic ||
    state?.teaching_result?.topic ||
    ''

  const sources =
    interrupt?.sources ||
    state?.verification_result?.sources ||
    []

  const qualityNotes =
    interrupt?.verification_reason ||
    state?.verification_result?.verification_reason ||
    ''

  return (
    <section className="content-card lesson-complete-card">
      <div className="eyebrow">YOUR LEARNING SESSION</div>

      <h1>Let's learn {showTopic(topic)}.</h1>

      {topic && (
        <div className="lesson-topic">
          {showTopic(topic)}
        </div>
      )}

      <p className="intro">
        Explore the lesson below at your own pace. When you feel
        comfortable with the concepts, test your understanding with
        a short practice quiz.
      </p>

      <div className="lesson-complete-message">
        <strong>Your learning journey, your pace.</strong>

        <p>
          Read through the explanations and examples. Your practice
          answers will help LearnLens identify what you've understood
          and what you may need to revisit.
        </p>
      </div>

      {lesson && (
        <div className="lesson-preview">
          <div className="section-label">LESSON CONTENT</div>

          <div className="markdown-content lesson-body">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {lesson}
            </ReactMarkdown>
          </div>
        </div>
      )}

      {sources.length > 0 && (
        <div className="lesson-sources">
          <div className="section-label">YOUR LEARNING SOURCES</div>

          <div className="source-list">
            {sources.map((source, index) => {
              const sourceName =
                source.source_name ||
                source.filename ||
                source.title ||
                source.name ||
                source.url?.split('/').pop() ||
                `Learning material ${index + 1}`

              return (
                <div
                  className="source-item"
                  key={source.source_id || index}
                >
                  <span className="source-item-icon">PDF</span>

                  <div className="source-item-details">
                    <strong>{sourceName}</strong>

                    {source.source_type && (
                      <span>
                        {source.source_type.replaceAll('_', ' ')}
                      </span>
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {qualityNotes && (
        <p className="field-hint">
          {qualityNotes}
        </p>
      )}

      <div className="lesson-complete-actions">
        <button
          className="primary-button"
          disabled={loading}
          onClick={() =>
            submitLessonReview({
              decision: 'approve',
              feedback: '',
            })
          }
        >
          {loading ? 'Preparing practice...' : "I'm ready to practice"}
          <span>→</span>
        </button>
      </div>
    </section>
  )
}


 function renderQuiz() {
  const questions = interrupt?.questions || quiz?.questions || []

  const answeredCount = questions.filter(
    (question) => answers[question.id]?.trim()
  ).length

  return (
    <section className="content-card">

      <div className="eyebrow">
        QUICK PRACTICE
      </div>

      <h1>
        Let's see what you remember.
      </h1>

      <p className="intro">
        Answer each question in your own words. Every question
        is evaluated separately so LearnLens can understand
        exactly what you know.
      </p>

      <div className="quiz-meta">
        <span>
          {showTopic(interrupt?.topic || currentTopic?.topic)}
        </span>

        <span>
          {answeredCount} of {questions.length} answered
        </span>
      </div>

      <div className="progress-track">
        <div
          className="progress-fill"
          style={{
            width: `${
              questions.length
                ? (answeredCount / questions.length) * 100
                : 0
            }%`,
          }}
        />
      </div>

      <form onSubmit={submitQuiz}>

        {questions.map((question, index) => (
          <div
            className="question-block"
            key={question.id}
          >

            <div className="question-number">
              QUESTION {index + 1} OF {questions.length}
            </div>

            <label htmlFor={`quiz-${question.id}`}>
              {question.question}
            </label>

            <textarea
              id={`quiz-${question.id}`}
              rows={4}
              placeholder="Explain your answer in your own words..."
              value={answers[question.id] || ''}
              onChange={(event) =>
                updateAnswer(
                  question.id,
                  event.target.value
                )
              }
            />

          </div>
        ))}

        <div className="quiz-actions">

          <button
            className="primary-button"
            disabled={loading}
          >
            {loading
              ? 'Evaluating your answers...'
              : 'Submit practice'}
            <span>→</span>
          </button>

          <button
            type="button"
            className="secondary-button"
            disabled={loading}
            onClick={() => resumeLearning([])}
          >
            Skip practice
          </button>

        </div>

      </form>

    </section>
  )
}

  function renderResults() {
  const evaluations = evaluation?.evaluations || []

  const percent = evaluation?.total_possible
    ? Math.round(
        (evaluation.total_score / evaluation.total_possible) * 100
      )
    : 0

  const topic =
    evaluation?.topic ||
    interrupt?.topic ||
    currentTopic?.topic ||
    teaching?.topic ||
    ''

  let resultTitle = 'Keep building your understanding.'
  let resultMessage =
    'Your answers give LearnLens useful information about what to strengthen next.'

  if (percent >= 85) {
    resultTitle = 'Excellent understanding.'
    resultMessage =
      'You demonstrated a strong understanding of this topic. LearnLens can move you forward.'
  } else if (percent >= 70) {
    resultTitle = 'Good understanding.'
    resultMessage =
      'You understand most of this topic. A little reinforcement will help make it stronger.'
  } else if (percent >= 40) {
    resultTitle = 'You’re getting there.'
    resultMessage =
      'You understand some of the topic, but a few areas need more practice.'
  } else {
    resultTitle = 'Let’s strengthen this.'
    resultMessage =
      'Some important parts of this topic still need attention. LearnLens will use this result to adapt your next lesson.'
  }

  return (
    <section className="content-card">

      <div className="eyebrow">
        PRACTICE COMPLETE
      </div>

      <h1>
        {resultTitle}
      </h1>

      <p className="intro">
        {resultMessage}
      </p>

      {evaluation && !evaluation.skipped && (
        <div className="score-panel">

          <div className="score-circle">
            <strong>{percent}%</strong>
          </div>

          <div>
            <p className="muted">
              {showTopic(topic)}
            </p>

            <h2>
              {evaluation.total_score} / {evaluation.total_possible}
            </h2>

            <p className="muted">
              Overall practice score
            </p>
          </div>

        </div>
      )}

      {evaluation?.skipped && (
        <div className="review-notes">
          <h3>Practice skipped</h3>

          <p className="muted">
            Your answers were not evaluated, so this practice
            session did not change your learning profile.
          </p>
        </div>
      )}

      {!evaluation?.skipped && evaluations.length > 0 && (
        <div className="results-section">

          <h2>How you did</h2>

          {evaluations.map((item) => {

            const questionPercent =
              item.max_marks
                ? Math.round(
                    (item.awarded_marks / item.max_marks) * 100
                  )
                : null

            return (
              <div
                className="feedback-item"
                key={item.question_id}
              >

                <div className="feedback-heading">

                  <strong>
                    Question {item.question_id}
                  </strong>

                  <span>
                    {item.awarded_marks}
                    {item.max_marks
                      ? ` / ${item.max_marks}`
                      : ' marks'}
                  </span>

                </div>

                {questionPercent !== null && (
                  <p className="muted">
                    {questionPercent}% on this question
                  </p>
                )}

                <p>
                  {item.feedback}
                </p>

                {item.correct_points?.length > 0 && (
                  <div className="feedback-positive">
                    <strong>What you got right</strong>

                    <ul>
                      {item.correct_points.map(
                        (point, index) => (
                          <li key={index}>
                            {point}
                          </li>
                        )
                      )}
                    </ul>
                  </div>
                )}

                {item.missing_points?.length > 0 && (
                  <div className="feedback-missing">
                    <strong>Worth reviewing</strong>

                    <ul>
                      {item.missing_points.map(
                        (point, index) => (
                          <li key={index}>
                            {point}
                          </li>
                        )
                      )}
                    </ul>
                  </div>
                )}

              </div>
            )
          })}

        </div>
      )}

      {!evaluation?.skipped && evaluations.length > 0 && (
        <div className="lesson-complete-message">

          <h3>
            LearnLens will use this result
          </h3>

          <p className="muted">
            Your performance is added to your learning profile.
            Your next lesson can focus on areas that need more
            practice instead of simply following a fixed sequence.
          </p>

        </div>
      )}

      <div className="lesson-actions">

        <button
          className="primary-button"
          onClick={() =>
            resumeLearning({
              decision: 'continue',
            })
          }
        >
          Continue learning
          <span>→</span>
        </button>

      </div>

    </section>
  )
}

function renderProgress() {
  const mastery = profile?.topic_mastery || []

  const normalizeTopic = (value) =>
    String(value || '')
      .toLowerCase()
      .replace(/[_-]+/g, ' ')
      .trim()

  const masteredCount = mastery.filter(
    (item) => item.status === 'mastered'
  ).length

  const developingCount = mastery.filter(
    (item) => ['moderate', 'strong'].includes(item.status)
  ).length

const needsPracticeCount = mastery.filter(
  (item) => ['weak', 'not_learned', 'unknown'].includes(item.status)
).length

  return (
    <section className="content-card">
      <div className="eyebrow">YOUR LEARNING PROFILE</div>

      <h1>Progress that adapts to you.</h1>

      <p className="intro">
        {profile?.learning_goal || learningGoal}
      </p>

      <div className="stats-grid">
        <div className="stat-card">
          <span>TOPICS TRACKED</span>
          <strong>{mastery.length}</strong>
        </div>

        <div className="stat-card">
          <span>MASTERED</span>
          <strong>{masteredCount}</strong>
        </div>

        <div className="stat-card">
          <span>DEVELOPING</span>
          <strong>{developingCount}</strong>
        </div>

        <div className="stat-card">
          <span>NEEDS PRACTICE</span>
          <strong>{needsPracticeCount}</strong>
        </div>
      </div>

      <h2 className="subheading">Topic mastery</h2>

      {mastery.length === 0 ? (
        <p className="muted">
          Your mastery information will appear here after assessment.
        </p>
      ) : (
        mastery.map((item) => (
          <div className="mastery-item" key={item.topic}>
            <div className="mastery-heading">
              <strong>{showTopic(item.topic)}</strong>
              <span>{statusLabel(item.status)}</span>
            </div>

            <div className="progress-track">
              <div
                className="progress-fill"
                style={{ width: `${scorePercent(item)}%` }}
              />
            </div>

            <div className="mastery-score">
              {scorePercent(item)}% assessed mastery
            </div>
          </div>
        ))
      )}

      {profile?.strengths?.length > 0 && (
        <>
          <h2 className="subheading">Strengths</h2>

          <ul className="profile-list">
            {profile.strengths.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ul>
        </>
      )}

      {profile?.knowledge_gaps?.length > 0 && (
        <>
          <h2 className="subheading">Areas to improve</h2>

          <ul className="profile-list">
            {profile.knowledge_gaps.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ul>
        </>
      )}

      <h2 className="subheading">Learning path</h2>

      {topicItems.map((item, index) => {
        const topicMastery = mastery.find(
          (masteryItem) =>
            normalizeTopic(masteryItem.topic) ===
            normalizeTopic(item.topic)
        )

        const pathStatus = topicMastery?.status || item.status

        const pathReasons = {
          unknown:
            'Your knowledge of this topic has not been assessed yet.',
          not_learned:
            'Build the foundations of this topic before moving ahead.',
          weak:
            'Focus on the knowledge gaps identified during practice.',
          moderate:
            'You have a foundation here. Practice the areas that still need work.',
          strong:
            'You have demonstrated strong understanding. Review if needed.',
          mastered:
            'You have mastered this topic. Move forward unless review is needed.',
        }

        const pathReason =
          pathReasons[pathStatus] ||
          (topicMastery ? item.reason : item.reason)

        return (
          <div
            className="path-item"
            key={`${item.topic}-${index}`}
          >
            <div className="path-number">
              {String(index + 1).padStart(2, '0')}
            </div>

            <div className="path-details">
              <strong>{showTopic(item.topic)}</strong>
              <p>{pathReason}</p>
            </div>

            <span className="path-status">
              {statusLabel(pathStatus)}
            </span>
          </div>
        )
      })}

      <button
        className="secondary-button"
        onClick={() => setView('learn')}
      >
        Back to learning
      </button>
    </section>
  )
}


 function renderWorkspace() {
  if (view === 'progress') return renderProgress()

  if (!sessionId) return renderHome()

  if (evaluation) return renderResults()

  if (
  pathReady &&
  !interrupt?.type
) return renderPathReview()

   if (interrupt?.type === 'diagnostic') {
    return renderDiagnostic()
  }

  if (lessonStarted && (teaching || verification)) {
    return renderLessonReview()
  }

  if (
    interrupt?.type === 'lesson_review' ||
    interrupt?.type === 'lesson_checkpoint'
  ) {
    return renderLessonReview()
  }

  if (interrupt?.type === 'practice_quiz') {
    return renderQuiz()
  }


if (state?.completed && !interrupt) {
  const mastery = profile?.topic_mastery || []


const masteredCount = mastery.filter(
  (item) => item.status === 'mastered'
).length

const developingCount = mastery.filter(
  (item) => ['moderate', 'strong'].includes(item.status)
).length

const needsPracticeCount = mastery.filter(
  (item) => ['weak', 'not_learned', 'unknown'].includes(item.status)
).length


  const assessedTopics = mastery.filter(
    (item) =>
      typeof item.score === 'number' &&
      item.status !== 'unknown' &&
      item.status !== 'not_learned'
  )

  const averageMastery = assessedTopics.length
    ? Math.round(
        assessedTopics.reduce((sum, item) => sum + item.score, 0) /
          assessedTopics.length *
          100
      )
    : null

  const strengths = profile?.strengths || []
  const knowledgeGaps = profile?.knowledge_gaps || []

  return (
    <section className="content-card completion-card">
      <div className="completion-icon">✓</div>

      <div className="eyebrow">LEARNING JOURNEY COMPLETED</div>

      <h1>Look how far you've come.</h1>

      <p className="intro">
        You've completed your learning goal:{' '}
        <strong>
          {profile?.learning_goal || learningGoal || 'Your learning journey'}
        </strong>
        . Take a moment to celebrate what you've learned and see what you
        can strengthen next.
      </p>

      <div className="stats-grid">
        <div className="stat-card">
          <span>TOPICS COVERED</span>
          <strong>{mastery.length}</strong>
        </div>

        <div className="stat-card">
          <span>MASTERED</span>
          <strong>{masteredCount}</strong>
        </div>

        <div className="stat-card">
          <span>DEVELOPING</span>
          <strong>{developingCount}</strong>
        </div>

        <div className="stat-card">
          <span>NEEDS PRACTICE</span>
          <strong>{needsPracticeCount}</strong>
        </div>
      </div>

      {averageMastery !== null && (
        <div className="mastery-summary">
          <h2 className="subheading">Your learning progress</h2>

          <div className="mastery-heading">
            <strong>Average assessed topic score</strong>
            <span>{averageMastery}%</span>
          </div>

          <div className="progress-track">
            <div
              className="progress-fill"
              style={{ width: `${averageMastery}%` }}
            />
          </div>
        </div>
      )}

      {strengths.length > 0 && (
        <>
          <h2 className="subheading">What you've gained</h2>

          <ul className="profile-list">
            {strengths.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ul>
        </>
      )}

      {knowledgeGaps.length > 0 ? (
        <>
          <h2 className="subheading">What to strengthen next</h2>

          <ul className="profile-list">
            {knowledgeGaps.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ul>
        </>
      ) : (
        <div className="lesson-complete-message">
          <strong>Keep building on what you've learned.</strong>
          <p>
            No specific knowledge gaps are currently recorded in your
            profile. Revisiting key concepts can help reinforce your
            understanding.
          </p>
        </div>
      )}

            <p className="intro">
        Finishing a learning goal is an achievement. Carry what you've
        learned into your next challenge.
      </p>

      <div className="completion-actions">
        <button
          className="primary-button"
          onClick={() => setView('progress')}
        >
          View my learning profile <span>→</span>
        </button>

        <button
          className="secondary-button"
          onClick={resetToHome}
        >
          Start a new learning goal
        </button>
      </div>
    </section>
  )
}


  return (
    <section className="content-card">
      <div className="eyebrow">YOUR LEARNING WORKSPACE</div>

      <h1>Preparing your next step.</h1>

      <p className="intro">
        Your learning session is active. If this message persists, check
        the API response in the browser's developer tools.
      </p>

      <button
        className="secondary-button"
        onClick={() => setView('progress')}
      >
        View learning profile
      </button>
    </section>
  )
}

return (
  <div
    className={`app-shell ${
      sidebarOpen ? '' : 'sidebar-collapsed'
    }`}
  >
    <aside className="sidebar">

      <button
        className="brand brand-button"
        onClick={resetToHome}
      >
        <span className="brand-icon">L</span>

        <span>
          <strong>LearnLens</strong>
          <small>PERSONAL AI TUTOR</small>
        </span>
      </button>

      <div className="sidebar-label">WORKSPACE</div>

      <button
        className={`nav-item ${
          view === 'learn' ? 'active' : ''
        }`}
        onClick={() => setView('learn')}
      >
        <span>⌂</span> Learn
      </button>

      <button
        className={`nav-item ${
          view === 'progress' ? 'active' : ''
        }`}
        onClick={() => setView('progress')}
        disabled={!profile}
      >
        <span>▥</span> My progress
      </button>

      <div className="sidebar-note">
        <span className="note-icon">✳</span>

        <h3>Learning, your way.</h3>

        <p>
          LearnLens adapts lessons and practice to your understanding, not
          the other way around.
        </p>
      </div>

      <button
        className="sidebar-footer profile-button"
        type="button"
        onClick={() => setView('progress')}
        disabled={!profile}
      >
        <div className="avatar">Y</div>

        <div>
          <strong>Your profile</strong>
          <span>View your learning progress</span>
        </div>
      </button>

    </aside>

    <main className="main-content">

      <header className="topbar">

        <div className="topbar-left">

          <button
            className="sidebar-toggle"
            type="button"
            onClick={() =>
              setSidebarOpen((open) => !open)
            }
            aria-label={
              sidebarOpen
                ? 'Hide sidebar'
                : 'Show sidebar'
            }
            title={
              sidebarOpen
                ? 'Hide sidebar'
                : 'Show sidebar'
            }
          >
            {sidebarOpen ? '←' : '☰'}
          </button>

          <span>
            {view === 'progress'
              ? 'My progress'
              : 'Learning workspace'}
          </span>

        </div>

        <div className="status">
          <span />
          AI tutor
        </div>

      </header>

      <div className="page-content">

        {error && (
          <div
            className="error-banner"
            role="alert"
          >
            <span>{error}</span>

            <button
              onClick={() => setError('')}
              aria-label="Dismiss error"
            >
              ×
            </button>
          </div>
        )}

        {renderWorkspace()}

      </div>

      <footer className="page-footer">
        LearnLens · Personalized learning, powered by AI
      </footer>

    </main>
  </div>
)
}

export default App