import { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { 
  Search, 
  Filter, 
  Building2, 
  TrendingUp, 
  Eye,
  Star,
  MapPin,
  Calendar,
  DollarSign,
  Users,
  ChevronLeft,
  ChevronRight
} from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'

const Companies = ({ onCompanyClick }) => {
  const [companies, setCompanies] = useState([])
  const [loading, setLoading] = useState(true)
  const [searchTerm, setSearchTerm] = useState('')
  const [selectedIndustry, setSelectedIndustry] = useState('')
  const [selectedStage, setSelectedStage] = useState('')
  const [currentPage, setCurrentPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)

  const industries = ['All', 'SaaS', 'FinTech', 'HealthTech', 'CleanTech', 'E-commerce', 'AI/ML']
  const stages = ['All', 'Seed', 'Series A', 'Series B', 'Series C', 'Growth', 'Pre-IPO']

  // Mock data
  useEffect(() => {
    const mockCompanies = [
      {
        id: 1,
        name: 'TechFlow Solutions',
        domain: 'techflow.com',
        industry: 'SaaS',
        sector: 'Enterprise Software',
        region: 'North America',
        country: 'United States',
        founded_year: 2018,
        employee_count: 145,
        funding_stage: 'Series B',
        total_funding: 25000000,
        valuation: 45000000,
        deal_readiness_score: 0.92,
        acquisition_likelihood: 0.87,
        growth_trajectory_score: 0.89,
        exit_timing_score: 0.84,
        risk_score: 0.23,
        overall_score: 0.89,
        last_crawled: '2024-01-15T10:30:00Z'
      },
      {
        id: 2,
        name: 'DataVault Inc',
        domain: 'datavault.io',
        industry: 'Data Analytics',
        sector: 'Big Data',
        region: 'Europe',
        country: 'United Kingdom',
        founded_year: 2016,
        employee_count: 89,
        funding_stage: 'Series C',
        total_funding: 45000000,
        valuation: 120000000,
        deal_readiness_score: 0.87,
        acquisition_likelihood: 0.91,
        growth_trajectory_score: 0.82,
        exit_timing_score: 0.88,
        risk_score: 0.19,
        overall_score: 0.84,
        last_crawled: '2024-01-14T15:45:00Z'
      },
      {
        id: 3,
        name: 'GreenTech Innovations',
        domain: 'greentech-innov.com',
        industry: 'CleanTech',
        sector: 'Renewable Energy',
        region: 'North America',
        country: 'Canada',
        founded_year: 2019,
        employee_count: 67,
        funding_stage: 'Series A',
        total_funding: 12000000,
        valuation: 28000000,
        deal_readiness_score: 0.79,
        acquisition_likelihood: 0.74,
        growth_trajectory_score: 0.86,
        exit_timing_score: 0.71,
        risk_score: 0.31,
        overall_score: 0.81,
        last_crawled: '2024-01-13T09:20:00Z'
      },
      {
        id: 4,
        name: 'HealthAI Systems',
        domain: 'healthai.tech',
        industry: 'HealthTech',
        sector: 'Medical AI',
        region: 'North America',
        country: 'United States',
        founded_year: 2020,
        employee_count: 34,
        funding_stage: 'Seed',
        total_funding: 5500000,
        valuation: 15000000,
        deal_readiness_score: 0.82,
        acquisition_likelihood: 0.69,
        growth_trajectory_score: 0.91,
        exit_timing_score: 0.65,
        risk_score: 0.28,
        overall_score: 0.78,
        last_crawled: '2024-01-12T14:10:00Z'
      },
      {
        id: 5,
        name: 'FinanceBot Pro',
        domain: 'financebot.pro',
        industry: 'FinTech',
        sector: 'Personal Finance',
        region: 'Asia',
        country: 'Singapore',
        founded_year: 2017,
        employee_count: 123,
        funding_stage: 'Series B',
        total_funding: 32000000,
        valuation: 67000000,
        deal_readiness_score: 0.74,
        acquisition_likelihood: 0.81,
        growth_trajectory_score: 0.76,
        exit_timing_score: 0.79,
        risk_score: 0.25,
        overall_score: 0.76,
        last_crawled: '2024-01-11T11:30:00Z'
      }
    ]

    setTimeout(() => {
      setCompanies(mockCompanies)
      setTotalPages(Math.ceil(mockCompanies.length / 10))
      setLoading(false)
    }, 1000)
  }, [])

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

  const filteredCompanies = companies.filter(company => {
    const matchesSearch = company.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         company.industry.toLowerCase().includes(searchTerm.toLowerCase())
    const matchesIndustry = !selectedIndustry || selectedIndustry === 'All' || company.industry === selectedIndustry
    const matchesStage = !selectedStage || selectedStage === 'All' || company.funding_stage === selectedStage
    
    return matchesSearch && matchesIndustry && matchesStage
  })

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div className="h-8 bg-gray-200 rounded w-48 animate-pulse"></div>
          <div className="h-10 bg-gray-200 rounded w-32 animate-pulse"></div>
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-6">
          {[...Array(6)].map((_, i) => (
            <Card key={i} className="animate-pulse">
              <CardContent className="p-6">
                <div className="h-4 bg-gray-200 rounded w-3/4 mb-4"></div>
                <div className="h-3 bg-gray-200 rounded w-1/2 mb-2"></div>
                <div className="h-3 bg-gray-200 rounded w-2/3"></div>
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
          <h2 className="text-3xl font-bold text-gray-900">Companies</h2>
          <p className="text-gray-600 mt-1">Discover and analyze private market opportunities</p>
        </div>
        <Button className="bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700">
          <Building2 className="w-4 h-4 mr-2" />
          Add Company
        </Button>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-6">
          <div className="flex flex-col lg:flex-row gap-4">
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-4 h-4" />
                <Input
                  placeholder="Search companies..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>
            <div className="flex gap-4">
              <select
                value={selectedIndustry}
                onChange={(e) => setSelectedIndustry(e.target.value)}
                className="px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                {industries.map(industry => (
                  <option key={industry} value={industry === 'All' ? '' : industry}>
                    {industry}
                  </option>
                ))}
              </select>
              <select
                value={selectedStage}
                onChange={(e) => setSelectedStage(e.target.value)}
                className="px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                {stages.map(stage => (
                  <option key={stage} value={stage === 'All' ? '' : stage}>
                    {stage}
                  </option>
                ))}
              </select>
              <Button variant="outline">
                <Filter className="w-4 h-4 mr-2" />
                More Filters
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Results count */}
      <div className="flex items-center justify-between">
        <p className="text-sm text-gray-600">
          Showing {filteredCompanies.length} companies
        </p>
        <div className="flex items-center space-x-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setCurrentPage(Math.max(1, currentPage - 1))}
            disabled={currentPage === 1}
          >
            <ChevronLeft className="w-4 h-4" />
          </Button>
          <span className="text-sm text-gray-600">
            Page {currentPage} of {totalPages}
          </span>
          <Button
            variant="outline"
            size="sm"
            onClick={() => setCurrentPage(Math.min(totalPages, currentPage + 1))}
            disabled={currentPage === totalPages}
          >
            <ChevronRight className="w-4 h-4" />
          </Button>
        </div>
      </div>

      {/* Companies Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-6">
        <AnimatePresence>
          {filteredCompanies.map((company, index) => (
            <motion.div
              key={company.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ delay: index * 0.1 }}
            >
              <Card className="hover:shadow-lg transition-shadow cursor-pointer group">
                <CardHeader className="pb-3">
                  <div className="flex items-start justify-between">
                    <div className="flex items-center space-x-3">
                      <div className="w-10 h-10 bg-gradient-to-r from-blue-500 to-purple-500 rounded-lg flex items-center justify-center text-white font-bold">
                        {company.name.charAt(0)}
                      </div>
                      <div>
                        <CardTitle className="text-lg group-hover:text-blue-600 transition-colors">
                          {company.name}
                        </CardTitle>
                        <p className="text-sm text-gray-500">{company.domain}</p>
                      </div>
                    </div>
                    <Badge className={getScoreColor(company.overall_score)}>
                      {(company.overall_score * 100).toFixed(0)}%
                    </Badge>
                  </div>
                </CardHeader>
                
                <CardContent className="space-y-4">
                  <div className="flex items-center justify-between text-sm">
                    <div className="flex items-center space-x-2">
                      <Badge variant="secondary">{company.industry}</Badge>
                      <Badge variant="outline">{company.funding_stage}</Badge>
                    </div>
                    {company.overall_score >= 0.8 && (
                      <Star className="w-4 h-4 text-yellow-500 fill-current" />
                    )}
                  </div>

                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div className="flex items-center space-x-2">
                      <MapPin className="w-4 h-4 text-gray-400" />
                      <span className="text-gray-600">{company.country}</span>
                    </div>
                    <div className="flex items-center space-x-2">
                      <Calendar className="w-4 h-4 text-gray-400" />
                      <span className="text-gray-600">{company.founded_year}</span>
                    </div>
                    <div className="flex items-center space-x-2">
                      <Users className="w-4 h-4 text-gray-400" />
                      <span className="text-gray-600">{company.employee_count} employees</span>
                    </div>
                    <div className="flex items-center space-x-2">
                      <DollarSign className="w-4 h-4 text-gray-400" />
                      <span className="text-gray-600">{formatCurrency(company.valuation)}</span>
                    </div>
                  </div>

                  <div className="space-y-2">
                    <div className="flex justify-between text-xs text-gray-600">
                      <span>Deal Readiness</span>
                      <span>{(company.deal_readiness_score * 100).toFixed(0)}%</span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div
                        className="bg-gradient-to-r from-blue-500 to-purple-500 h-2 rounded-full transition-all duration-300"
                        style={{ width: `${company.deal_readiness_score * 100}%` }}
                      />
                    </div>
                  </div>

                  <div className="flex items-center justify-between pt-2">
                    <div className="flex items-center space-x-2">
                      <TrendingUp className="w-4 h-4 text-green-500" />
                      <span className="text-xs text-gray-600">
                        Growth: {(company.growth_trajectory_score * 100).toFixed(0)}%
                      </span>
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => onCompanyClick?.(company.id)}
                    >
                      <Eye className="w-4 h-4 mr-1" />
                      View
                    </Button>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>

      {filteredCompanies.length === 0 && (
        <div className="text-center py-12">
          <Building2 className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">No companies found</h3>
          <p className="text-gray-600">Try adjusting your search criteria or filters.</p>
        </div>
      )}
    </div>
  )
}

export default Companies

