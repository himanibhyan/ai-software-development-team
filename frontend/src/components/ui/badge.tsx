import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '@/lib/utils';

const badgeVariants = cva(
  'inline-flex items-center rounded-md px-2.5 py-0.5 text-code-label font-mono transition-colors focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2',
  {
    variants: {
      variant: {
        default:
          'border-transparent bg-primary text-on-primary shadow',
        secondary:
          'border-transparent bg-secondary text-on-secondary',
        destructive:
          'border-transparent bg-error-container text-on-error-container shadow',
        outline: 'text-on-surface border border-outline-variant',
        success:
          'border-transparent bg-tertiary/10 text-tertiary',
        warning:
          'border-transparent bg-amber-500/10 text-amber-400',
        info: 'border-transparent bg-primary-container/10 text-primary-container',
      },
    },
    defaultVariants: {
      variant: 'default',
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return (
    <div className={cn(badgeVariants({ variant }), className)} {...props} />
  );
}

export { Badge, badgeVariants };
