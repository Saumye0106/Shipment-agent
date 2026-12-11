import React from 'react';
import { Card } from '../components/ui/Card';
import { QueryInput } from '../components/features/QueryInput';

export const LandingPage: React.FC = () => {
  return (
    <div className="flex flex-col gap-8 pb-10">
      {/* Top Stats Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card>
          <div className="flex justify-between items-start">
            <div>
              <p className="text-sm font-medium text-slate-500 mb-1">Total Revenue</p>
              <h3 className="text-3xl font-bold text-slate-900">$59,860</h3>
              <p className="text-sm text-green-600 mt-2 flex items-center">
                <span className="bg-green-100 text-green-700 px-1.5 py-0.5 rounded-full text-xs font-semibold mr-2">↑ 18%</span>
                +$10,774 vs last month
              </p>
            </div>
            <div className="w-10 h-10 rounded-full border border-gray-100 flex items-center justify-center font-bold text-slate-600">
              $
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex justify-between items-start">
            <div>
              <p className="text-sm font-medium text-slate-500 mb-1">Total Shipment</p>
              <h3 className="text-3xl font-bold text-slate-900">95,380</h3>
              <p className="text-sm text-green-600 mt-2 flex items-center">
                <span className="bg-green-100 text-green-700 px-1.5 py-0.5 rounded-full text-xs font-semibold mr-2">↑ 20%</span>
                +$19,706 vs last month
              </p>
            </div>
            <div className="w-10 h-10 rounded-full border border-gray-100 flex items-center justify-center font-bold text-slate-600">
              📦
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex justify-between items-start">
            <div>
              <p className="text-sm font-medium text-slate-500 mb-1">Total Customer</p>
              <h3 className="text-3xl font-bold text-slate-900">24,560</h3>
              <p className="text-sm text-green-600 mt-2 flex items-center">
                <span className="bg-green-100 text-green-700 px-1.5 py-0.5 rounded-full text-xs font-semibold mr-2">↑ 12%</span>
                +$2,948 vs last month
              </p>
            </div>
            <div className="w-10 h-10 rounded-full border border-gray-100 flex items-center justify-center font-bold text-slate-600">
              👥
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex justify-between items-start">
            <div>
              <p className="text-sm font-medium text-slate-500 mb-1">Total Transaction</p>
              <h3 className="text-3xl font-bold text-slate-900">45,120</h3>
              <p className="text-sm text-red-500 mt-2 flex items-center">
                <span className="bg-red-100 text-red-700 px-1.5 py-0.5 rounded-full text-xs font-semibold mr-2">↓ 4%</span>
                -1,804 vs last month
              </p>
            </div>
            <div className="w-10 h-10 rounded-full border border-gray-100 flex items-center justify-center font-bold text-slate-600">
              ⇄
            </div>
          </div>
        </Card>
      </div>

      {/* AI Orchestration Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2 bg-[#1C2434] text-white border-none p-8">
          <h3 className="text-xl font-bold mb-6 flex items-center gap-2 text-white">
            <span className="w-2 h-2 rounded-full bg-primary-500 animate-pulse" />
            AI Shipment Orchestration
          </h3>
          <QueryInput />
        </Card>
        
        <Card className="bg-primary-500 flex flex-col justify-between border-none text-slate-900 overflow-hidden relative">
            <div className="z-10 relative">
                <span className="inline-block bg-white text-slate-900 text-xs font-bold px-3 py-1 rounded-full mb-4">Premium</span>
                <h3 className="text-3xl font-bold leading-tight mb-6">
                  Unlock and Gain Access to<br/>+15 More Features
                </h3>
                <button className="bg-white text-slate-900 px-6 py-3 rounded-full font-bold shadow-sm hover:shadow-md transition-shadow">
                  Try It Now
                </button>
            </div>
            <div className="absolute -bottom-10 -right-10 w-48 h-48 bg-primary-400 rounded-full blur-2xl opacity-50"></div>
        </Card>
      </div>

      {/* Shipping List Table (Mock) */}
      <Card>
        <div className="flex justify-between items-center mb-6">
          <h3 className="text-lg font-bold text-slate-800 flex items-center gap-2">
            📄 Shipping List
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="text-xs text-slate-400 uppercase tracking-wider border-b border-gray-100">
                <th className="pb-3 font-medium">Tracking Number</th>
                <th className="pb-3 font-medium">Courier</th>
                <th className="pb-3 font-medium">Status</th>
                <th className="pb-3 font-medium">Cost</th>
              </tr>
            </thead>
            <tbody>
              {[
                { id: '#809776', courier: 'DHL Express', status: 'On The Way', cost: '$5,580' },
                { id: '#540775', courier: 'DHL Express', status: 'In Transit', cost: '$2,540' },
                { id: '#965776', courier: 'USPS', status: 'In Sorting Centre', cost: '$780' }
              ].map((row, i) => (
                <tr key={i} className="border-b border-gray-50 last:border-0">
                  <td className="py-4 font-medium text-sm text-slate-700">{row.id}</td>
                  <td className="py-4 text-sm font-medium">
                    <span className="flex items-center gap-2">
                      <span className="w-5 h-5 rounded bg-yellow-400 text-red-600 flex items-center justify-center text-[10px] font-bold">D</span>
                      {row.courier}
                    </span>
                  </td>
                  <td className="py-4">
                    <span className={`px-3 py-1 rounded-full text-xs font-semibold ${row.status === 'On The Way' ? 'bg-orange-100 text-orange-600' : row.status === 'In Transit' ? 'bg-blue-100 text-blue-600' : 'bg-purple-100 text-purple-600'}`}>
                      {row.status}
                    </span>
                  </td>
                  <td className="py-4 text-sm font-medium text-slate-700">{row.cost}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};