import clsx from 'clsx';

interface BadgeProps {
  children: React.ReactNode;
  variant?: 'green' | 'red' | 'gray' | 'blue' | 'yellow';
  size?: 'sm' | 'md';
  className?: string;
}

const variantStyles = {
  green: 'bg-green-900/60 text-green-400 border border-green-800',
  red: 'bg-red-900/60 text-red-400 border border-red-800',
  gray: 'bg-gray-800 text-gray-400 border border-gray-700',
  blue: 'bg-blue-900/60 text-blue-400 border border-blue-800',
  yellow: 'bg-yellow-900/60 text-yellow-400 border border-yellow-800',
};

const sizeStyles = {
  sm: 'text-xs px-2 py-0.5',
  md: 'text-sm px-2.5 py-1',
};

export default function Badge({
  children,
  variant = 'gray',
  size = 'sm',
  className,
}: BadgeProps) {
  return (
    <span
      className={clsx(
        'inline-flex items-center font-semibold rounded-full',
        variantStyles[variant],
        sizeStyles[size],
        className
      )}
    >
      {children}
    </span>
  );
}
