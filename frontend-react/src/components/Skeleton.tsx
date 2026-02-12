import React from 'react';

interface SkeletonProps {
  className?: string;
}

export const Skeleton: React.FC<SkeletonProps> = ({ className = '' }) => (
  <div className={`skeleton rounded ${className}`} />
);

export const StockCardSkeleton: React.FC = () => (
  <div className="bg-white rounded-xl p-4 border border-gray-100">
    <div className="flex items-start justify-between mb-3">
      <div className="flex-1">
        <Skeleton className="h-5 w-20 mb-2" />
        <Skeleton className="h-4 w-32" />
      </div>
      <Skeleton className="h-6 w-6 rounded-full" />
    </div>
    <div className="flex items-end justify-between">
      <div>
        <Skeleton className="h-7 w-28 mb-2" />
        <Skeleton className="h-4 w-16" />
      </div>
      <Skeleton className="h-8 w-20" />
    </div>
  </div>
);

export const TableRowSkeleton: React.FC = () => (
  <tr className="border-b border-gray-50">
    <td className="py-4 px-4"><Skeleton className="h-5 w-16" /></td>
    <td className="py-4 px-4"><Skeleton className="h-5 w-32" /></td>
    <td className="py-4 px-4"><Skeleton className="h-5 w-20" /></td>
    <td className="py-4 px-4"><Skeleton className="h-5 w-16" /></td>
    <td className="py-4 px-4"><Skeleton className="h-5 w-24" /></td>
  </tr>
);

export default Skeleton;
