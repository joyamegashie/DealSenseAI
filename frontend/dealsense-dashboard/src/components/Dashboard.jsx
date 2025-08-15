import { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { 
  TrendingUp, 
  Building2, 
  Target, 
  DollarSign,
  ArrowUpRight,
  ArrowDownRight,
  Eye,
  Star
} from 'lucide-react'
import { motion } from 'framer-motion'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts'

const Dashboard = ({ onCompanyClick }) => {
  const [analytics, setAnalytics] = useState(null)
  const [topCompanies, setTopCompanies] = useState([])
  const [loading, setLoading] = useState(true)

  // Mock data for demo
  useEffect(() => {
    // Simulate API call
    setTimeout(() => {
      setAnalytics({
        total_companies: 1247,
        scored_companies: 892,
        high_potential_companies: 156,
        scoring_coverage: 71.5
      })
      
      setTopCompanies([
        {
          id: 1,
          name: 'TechFlow Solutions',
          industry: 'SaaS',
          overall_score: 0.89,
          deal_readiness_score: 0.92,
          funding_stage: 'Series B',
          valuation: 45000000
        },
        {
          id: 2,
          name: 'DataVault Inc',
          industry: 'Data Analytics',
          overall_score: 0.84,
          deal_readiness_score: 0.87,
          funding_stage: 'Series C',
          valuation: 120000000
        },
        {
          id: 3,
          name: 'GreenTech Innovations',
          industry: 'CleanTech',
          overall_score: 0.81,
          deal_readiness_score: 0.79,
          funding_stage: 'Series A',
          valuation: 28000000
        },
        {
          id: 4,
          name: 'HealthAI Systems',
          industry: 'HealthTech',
          overall_score: 0.78,
          deal_readiness_score: 0.82,
          funding_stage: 'Seed',
          valuation: 15000000
        },
        {
          id: 5,
          name: 'FinanceBot Pro',
          industry: 'FinTech',
          overall_score: 0.76,
          deal_readiness_score: 0.74,
          funding_stage: 'Series B',
          valuation: 67000000
        }
      ])
      
      setLoading(false)
    }, 1000)
  }, [])

  const industryData = [
    { name: 'SaaS', value: 35, companies: 437 },
    { name: 'FinTech', value: 22, companies: 274 },
    { name: 'HealthTech', value: 18, companies: 224 },
    { name: 'CleanTech', value: 15, companies: 187 },
    { name: 'Other', value: 10, companies: 125 }
  ]

  const scoreDistribution = [
    { range: '0.8-1.0', count: 156, label: 'High Potential' },
    { range: '0.6-0.8', count: 324, label: 'Medium Potential' },
    { range: '0.4-0.6', count: 287, label: 'Low Potential' },
    { range: '0.0-0.4', count: 125, label: 'Very Low' }
  ]

  const COLORS = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6']

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    }).format(value)
  }

  const getScoreColor = (score) => {
    if (score >= 0.8) return 'text-green-600 bg-green-50 border-green-200'
    if (score >= 0.6) return 'text-blue-600 bg-blue-50 border-blue-200'
    if (score >= 0.4) return 'text-yellow-600 bg-yellow-50 border-yellow-200'
    return 'text-red-600 bg-red-50 border-red-200'
  }

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {[...Array(4)].map((_, i) => (
            <Card key={i} className="animate-pulse">
              <CardContent className="p-6">
                <div className="h-4 bg-gray-200 rounded w-3/4 mb-2"></div>
                <div className="h-8 bg-gray-200 rounded w-1/2"></div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-3xl font-bold text-gray-900">Deal Intelligence Dashboard</h2>
          <p className="text-gray-600 mt-1">Monitor private market opportunities and deal flow</p>
        </div>
        <Button className="bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700">
          <Target className="w-4 h-4 mr-2" />
          New Analysis
        </Button>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
        >
          <Card className="border-l-4 border-l-blue-500">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">Total Companies</p>
                  <p className="text-3xl font-bold text-gray-900">{analytics.total_companies.toLocaleString()}</p>
                </div>
                <Building2 className="w-8 h-8 text-blue-500" />
              </div>
              <div className="flex items-center mt-2">
                <ArrowUpRight className="w-4 h-4 text-green-500 mr-1" />
                <span className="text-sm text-green-600">+12% from last month</span>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
        >
          <Card className="border-l-4 border-l-green-500">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">Scored Companies</p>
                  <p className="text-3xl font-bold text-gray-900">{analytics.scored_companies.toLocaleString()}</p>
                </div>
                <TrendingUp className="w-8 h-8 text-green-500" />
              </div>
              <div className="flex items-center mt-2">
                <span className="text-sm text-gray-600">{analytics.scoring_coverage}% coverage</span>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
        >
          <Card className="border-l-4 border-l-purple-500">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">High Potential</p>
                  <p className="text-3xl font-bold text-gray-900">{analytics.high_potential_companies}</p>
                </div>
                <Star className="w-8 h-8 text-purple-500" />
              </div>
              <div className="flex items-center mt-2">
                <ArrowUpRight className="w-4 h-4 text-green-500 mr-1" />
                <span className="text-sm text-green-600">+8% this week</span>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
        >
          <Card className="border-l-4 border-l-orange-500">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">Avg Deal Size</p>
                  <p className="text-3xl font-bold text-gray-900">$47M</p>
                </div>
                <DollarSign className="w-8 h-8 text-orange-500" />
              </div>
              <div className="flex items-center mt-2">
                <ArrowDownRight className="w-4 h-4 text-red-500 mr-1" />
                <span className="text-sm text-red-600">-3% from last quarter</span>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Industry Distribution */}
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.5 }}
        >
          <Card>
            <CardHeader>
              <CardTitle>Industry Distribution</CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={industryData}
                    cx="50%"
                    cy="50%"
                    labelLine={false}
                    label={({ name, value }) => `${name} ${value}%`}
                    outerRadius={80}
                    fill="#8884d8"
                    dataKey="value"
                  >
                    {industryData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </motion.div>

        {/* Score Distribution */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.6 }}
        >
          <Card>
            <CardHeader>
              <CardTitle>Score Distribution</CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={scoreDistribution}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="range" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="count" fill="#3B82F6" />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </motion.div>
      </div>

      {/* Top Companies */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.7 }}
      >
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Top Scoring Companies</CardTitle>
            <Button variant="outline" size="sm">
              View All
            </Button>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {topCompanies.map((company, index) => (
                <motion.div
                  key={company.id}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.8 + index * 0.1 }}
                  className="flex items-center justify-between p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors cursor-pointer"
                  onClick={() => onCompanyClick?.(company.id)}
                >
                  <div className="flex items-center space-x-4">
                    <div className="w-10 h-10 bg-gradient-to-r from-blue-500 to-purple-500 rounded-lg flex items-center justify-center text-white font-bold">
                      {company.name.charAt(0)}
                    </div>
                    <div>
                      <h4 className="font-semibold text-gray-900">{company.name}</h4>
                      <div className="flex items-center space-x-2 mt-1">
                        <Badge variant="secondary">{company.industry}</Badge>
                        <Badge variant="outline">{company.funding_stage}</Badge>
                      </div>
                    </div>
                  </div>
                  
                  <div className="flex items-center space-x-6">
                    <div className="text-right">
                      <p className="text-sm text-gray-600">Valuation</p>
                      <p className="font-semibold">{formatCurrency(company.valuation)}</p>
                    </div>
                    <div className="text-right">
                      <p className="text-sm text-gray-600">Overall Score</p>
                      <Badge className={getScoreColor(company.overall_score)}>
                        {(company.overall_score * 100).toFixed(0)}%
                      </Badge>
                    </div>
                    <Button variant="ghost" size="sm">
                      <Eye className="w-4 h-4" />
                    </Button>
                  </div>
                </motion.div>
              ))}
            </div>
          </CardContent>
        </Card>
      </motion.div>
    </div>
  )
}

export default Dashboard

