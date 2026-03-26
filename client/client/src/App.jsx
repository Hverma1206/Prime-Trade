import { useCallback, useEffect, useMemo, useState } from 'react'
import './App.css'

const TOKEN_KEY = 'prime_trade_token'

const STATUS_OPTIONS = [
  { label: 'Pending', value: 'pending' },
  { label: 'In Progress', value: 'in_progress' },
  { label: 'Completed', value: 'completed' },
]

function getErrorMessage(data, fallback = 'Request failed') {
  if (!data) return fallback
  if (typeof data.detail === 'string') return data.detail
  if (data.error?.message) return data.error.message
  if (Array.isArray(data.error?.details)) {
    const first = data.error.details[0]
    if (first?.msg) return first.msg
  }
  if (typeof data.message === 'string') return data.message
  return fallback
}

function App() {
  const [apiBase, setApiBase] = useState('http://127.0.0.1:8002')
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY) || '')
  const [view, setView] = useState('login')
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState({ type: '', text: '' })

  const [authForm, setAuthForm] = useState({ email: '', password: '' })
  const [me, setMe] = useState(null)
  const [tasks, setTasks] = useState([])

  const [taskForm, setTaskForm] = useState({ title: '', description: '' })
  const [savingTask, setSavingTask] = useState(false)
  const [editingId, setEditingId] = useState('')
  const [editForm, setEditForm] = useState({ title: '', description: '', status: 'pending' })

  const headers = useMemo(() => {
    return token
      ? {
          Authorization: `Bearer ${token}`,
        }
      : {}
  }, [token])

  const showMessage = (type, text) => setMessage({ type, text })

  const clearAuth = useCallback(() => {
    setToken('')
    setMe(null)
    setTasks([])
    localStorage.removeItem(TOKEN_KEY)
  }, [])

  const fetchMe = useCallback(async () => {
    const res = await fetch(`${apiBase}/api/v1/users/me`, {
      headers,
    })
    const data = await res.json().catch(() => ({}))

    if (!res.ok) {
      if (res.status === 401) clearAuth()
      throw new Error(getErrorMessage(data, 'Unable to fetch user profile'))
    }

    setMe(data)
  }, [apiBase, headers, clearAuth])

  const fetchTasks = useCallback(async () => {
    const res = await fetch(`${apiBase}/api/v1/tasks?skip=0&limit=100`, {
      headers,
    })
    const data = await res.json().catch(() => ({}))

    if (!res.ok) {
      if (res.status === 401) clearAuth()
      throw new Error(getErrorMessage(data, 'Unable to fetch tasks'))
    }

    setTasks(Array.isArray(data.items) ? data.items : [])
  }, [apiBase, headers, clearAuth])

  useEffect(() => {
    if (!token) return

    const run = async () => {
      setLoading(true)
      try {
        await fetchMe()
        await fetchTasks()
      } catch (err) {
        showMessage('error', err.message)
      } finally {
        setLoading(false)
      }
    }

    run()
  }, [token, fetchMe, fetchTasks])

  const onAuthSubmit = async (event) => {
    event.preventDefault()
    setLoading(true)
    setMessage({ type: '', text: '' })

    try {
      if (view === 'register') {
        const registerRes = await fetch(`${apiBase}/api/v1/auth/register`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(authForm),
        })
        const registerData = await registerRes.json().catch(() => ({}))

        if (!registerRes.ok) {
          throw new Error(getErrorMessage(registerData, 'Registration failed'))
        }

        showMessage('success', 'Registration successful. Please log in now.')
        setView('login')
      } else {
        const body = new URLSearchParams()
        body.append('username', authForm.email)
        body.append('password', authForm.password)

        const loginRes = await fetch(`${apiBase}/api/v1/auth/login`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
          },
          body,
        })
        const loginData = await loginRes.json().catch(() => ({}))

        if (!loginRes.ok || !loginData.access_token) {
          throw new Error(getErrorMessage(loginData, 'Login failed'))
        }

        localStorage.setItem(TOKEN_KEY, loginData.access_token)
        setToken(loginData.access_token)
        setAuthForm((prev) => ({ ...prev, password: '' }))
        showMessage('success', 'Logged in successfully.')
      }
    } catch (err) {
      showMessage('error', err.message)
    } finally {
      setLoading(false)
    }
  }

  const onLogout = () => {
    clearAuth()
    showMessage('success', 'You are logged out.')
  }

  const onCreateTask = async (event) => {
    event.preventDefault()
    setSavingTask(true)
    setMessage({ type: '', text: '' })

    try {
      const res = await fetch(`${apiBase}/api/v1/tasks`, {
        method: 'POST',
        headers: {
          ...headers,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          title: taskForm.title,
          description: taskForm.description || null,
        }),
      })
      const data = await res.json().catch(() => ({}))

      if (!res.ok) {
        throw new Error(getErrorMessage(data, 'Could not create task'))
      }

      setTaskForm({ title: '', description: '' })
      showMessage('success', 'Task created successfully.')
      await fetchTasks()
    } catch (err) {
      showMessage('error', err.message)
    } finally {
      setSavingTask(false)
    }
  }

  const startEdit = (task) => {
    setEditingId(task.id)
    setEditForm({
      title: task.title,
      description: task.description || '',
      status: task.status,
    })
  }

  const cancelEdit = () => {
    setEditingId('')
    setEditForm({ title: '', description: '', status: 'pending' })
  }

  const onUpdateTask = async (taskId) => {
    setMessage({ type: '', text: '' })
    try {
      const res = await fetch(`${apiBase}/api/v1/tasks/${taskId}`, {
        method: 'PUT',
        headers: {
          ...headers,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          title: editForm.title,
          description: editForm.description || null,
          status: editForm.status,
        }),
      })
      const data = await res.json().catch(() => ({}))

      if (!res.ok) {
        throw new Error(getErrorMessage(data, 'Could not update task'))
      }

      showMessage('success', 'Task updated successfully.')
      cancelEdit()
      await fetchTasks()
    } catch (err) {
      showMessage('error', err.message)
    }
  }

  const onDeleteTask = async (taskId) => {
    setMessage({ type: '', text: '' })
    try {
      const res = await fetch(`${apiBase}/api/v1/tasks/${taskId}`, {
        method: 'DELETE',
        headers,
      })

      if (!res.ok && res.status !== 204) {
        const data = await res.json().catch(() => ({}))
        throw new Error(getErrorMessage(data, 'Could not delete task'))
      }

      showMessage('success', 'Task deleted successfully.')
      await fetchTasks()
    } catch (err) {
      showMessage('error', err.message)
    }
  }

  const statusCounts = useMemo(() => {
    return tasks.reduce(
      (acc, task) => {
        if (task.status === 'completed') acc.completed += 1
        else if (task.status === 'in_progress') acc.inProgress += 1
        else acc.pending += 1
        return acc
      },
      { pending: 0, inProgress: 0, completed: 0 }
    )
  }, [tasks])

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="title-wrap">
          <h1>Task Control Panel</h1>
        </div>
    
      </header>

      {message.text ? <p className={`flash ${message.type}`}>{message.text}</p> : null}

      {!token ? (
        <section className="auth-card">
          <h2>{view === 'login' ? 'Welcome Back' : 'Create Your Account'}</h2>
          <p className="subtle">Secure access to your task dashboard.</p>
          <div className="mode-switch">
            <button
              className={view === 'login' ? 'active' : ''}
              onClick={() => setView('login')}
              type="button"
            >
              Log In
            </button>
            <button
              className={view === 'register' ? 'active' : ''}
              onClick={() => setView('register')}
              type="button"
            >
              Register
            </button>
          </div>

          <form className="auth-form" onSubmit={onAuthSubmit}>
            <label htmlFor="email">Email</label>
            <input
              id="email"
              type="email"
              value={authForm.email}
              onChange={(event) => setAuthForm((prev) => ({ ...prev, email: event.target.value }))}
              placeholder="name@example.com"
              required
            />

            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              value={authForm.password}
              onChange={(event) => setAuthForm((prev) => ({ ...prev, password: event.target.value }))}
              placeholder="At least 8 characters"
              required
              minLength={8}
            />

            <button disabled={loading} type="submit">
              {loading ? 'Please wait...' : view === 'login' ? 'Log In' : 'Create Account'}
            </button>
          </form>
        </section>
      ) : (
        <main className="dashboard">
          <section className="stats-row">
            <article className="stat-card">
              <p className="stat-label">Total Tasks</p>
              <p className="stat-value">{tasks.length}</p>
            </article>
            <article className="stat-card">
              <p className="stat-label">In Progress</p>
              <p className="stat-value">{statusCounts.inProgress}</p>
            </article>
            <article className="stat-card">
              <p className="stat-label">Completed</p>
              <p className="stat-value">{statusCounts.completed}</p>
            </article>
          </section>

          <section className="profile-card">
            <h2>Protected Dashboard</h2>
            {loading ? <p>Loading profile...</p> : null}
            {me ? (
              <ul>
                <li>
                  <strong>Email:</strong> {me.email}
                </li>
                <li>
                  <strong>Role:</strong> {me.role}
                </li>
                <li>
                  <strong>Status:</strong> {me.is_active ? 'Active' : 'Inactive'}
                </li>
              </ul>
            ) : null}
            <button className="ghost" type="button" onClick={onLogout}>
              Log Out
            </button>
          </section>

          <section className="task-card">
            <h2>Create Task</h2>
            <form className="task-form" onSubmit={onCreateTask}>
              <input
                type="text"
                value={taskForm.title}
                onChange={(event) => setTaskForm((prev) => ({ ...prev, title: event.target.value }))}
                placeholder="Task title"
                minLength={1}
                maxLength={120}
                required
              />
              <textarea
                value={taskForm.description}
                onChange={(event) => setTaskForm((prev) => ({ ...prev, description: event.target.value }))}
                placeholder="Description (optional)"
                maxLength={2000}
                rows={4}
              />
              <button disabled={savingTask} type="submit">
                {savingTask ? 'Saving...' : 'Create Task'}
              </button>
            </form>
          </section>

          <section className="task-list-card">
            <div className="task-list-head">
              <h2>Tasks</h2>
              <button className="ghost" type="button" onClick={fetchTasks}>
                Refresh
              </button>
            </div>

            {!tasks.length ? <p className="subtle">No tasks yet. Create your first one.</p> : null}

            <div className="task-grid">
              {tasks.map((task) => {
                const isEditing = editingId === task.id
                return (
                  <article key={task.id} className="task-item">
                    {isEditing ? (
                      <>
                        <input
                          value={editForm.title}
                          onChange={(event) => setEditForm((prev) => ({ ...prev, title: event.target.value }))}
                          minLength={1}
                          maxLength={120}
                        />
                        <textarea
                          value={editForm.description}
                          onChange={(event) => setEditForm((prev) => ({ ...prev, description: event.target.value }))}
                          maxLength={2000}
                          rows={3}
                        />
                        <select
                          value={editForm.status}
                          onChange={(event) => setEditForm((prev) => ({ ...prev, status: event.target.value }))}
                        >
                          {STATUS_OPTIONS.map((opt) => (
                            <option key={opt.value} value={opt.value}>
                              {opt.label}
                            </option>
                          ))}
                        </select>
                        <div className="row-actions">
                          <button type="button" onClick={() => onUpdateTask(task.id)}>
                            Save
                          </button>
                          <button className="ghost" type="button" onClick={cancelEdit}>
                            Cancel
                          </button>
                        </div>
                      </>
                    ) : (
                      <>
                        <h3>{task.title}</h3>
                        <p>{task.description || 'No description provided.'}</p>
                        <p className={`status ${task.status}`}>{task.status.replace('_', ' ')}</p>
                        <div className="row-actions">
                          <button type="button" onClick={() => startEdit(task)}>
                            Edit
                          </button>
                          <button className="danger" type="button" onClick={() => onDeleteTask(task.id)}>
                            Delete
                          </button>
                        </div>
                      </>
                    )}
                  </article>
                )
              })}
            </div>
          </section>
        </main>
      )}
    </div>
  )
}

export default App
