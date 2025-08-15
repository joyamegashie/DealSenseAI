import { useState, useEffect } from 'react'
import Layout from './components/Layout'
import Dashboard from './components/Dashboard'
import Companies from './components/Companies'
import Login from './components/Login'
import './App.css'

function App() {
  const [user, setUser] = useState(null)
  const [currentPage, setCurrentPage] = useState('dashboard')
  const [isRegisterMode, setIsRegisterMode] = useState(false)
  const [loading, setLoading] = useState(true)

  // Check for existing session on app load
  useEffect(() => {
    const savedUser = localStorage.getItem('dealsense_user')
    if (savedUser) {
      try {
        setUser(JSON.parse(savedUser))
      } catch (error) {
        localStorage.removeItem('dealsense_user')
      }
    }
    setLoading(false)
  }, [])

  const handleLogin = (userData) => {
    setUser(userData)
    localStorage.setItem('dealsense_user', JSON.stringify(userData))
  }

  const handleLogout = () => {
    setUser(null)
    localStorage.removeItem('dealsense_user')
    setCurrentPage('dashboard')
  }

  const handlePageChange = (pageId) => {
    setCurrentPage(pageId)
  }

  const handleCompanyClick = (companyId) => {
    // In a real app, this would navigate to company detail page
    console.log('View company:', companyId)
    // For now, just show an alert
    alert(`Company ${companyId} details would be shown here`)
  }

  const renderCurrentPage = () => {
    switch (currentPage) {
      case 'dashboard':
        return <Dashboard onCompanyClick={handleCompanyClick} />
      case 'companies':
        return <Companies onCompanyClick={handleCompanyClick} />
      case 'deals':
        return (
          <div className="text-center py-12">
            <h2 className="text-2xl font-bold text-gray-900 mb-4">Deal Flow</h2>
            <p className="text-gray-600">Deal flow management coming soon...</p>
          </div>
        )
      case 'analytics':
        return (
          <div className="text-center py-12">
            <h2 className="text-2xl font-bold text-gray-900 mb-4">Analytics</h2>
            <p className="text-gray-600">Advanced analytics dashboard coming soon...</p>
          </div>
        )
      case 'search':
        return (
          <div className="text-center py-12">
            <h2 className="text-2xl font-bold text-gray-900 mb-4">Search</h2>
            <p className="text-gray-600">Advanced search functionality coming soon...</p>
          </div>
        )
      default:
        return <Dashboard onCompanyClick={handleCompanyClick} />
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    )
  }

  if (!user) {
    return (
      <Login
        onLogin={handleLogin}
        onToggleMode={() => setIsRegisterMode(!isRegisterMode)}
        isRegisterMode={isRegisterMode}
      />
    )
  }

  return (
    <Layout
      currentPage={currentPage}
      onPageChange={handlePageChange}
      user={user}
      onLogout={handleLogout}
    >
      {renderCurrentPage()}
    </Layout>
  )
}

export default App
