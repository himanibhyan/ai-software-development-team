import * as React from 'react';
import { Slot } from '@radix-ui/react-slot';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '@/lib/utils';

const buttonVariants = cva(
  'inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-md text-body-sm font-medium transition-all focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-50 [&_svg]:pointer-events-none [&_svg]:size-4 [&_svg]:shrink-0 active:scale-95',
  {
    variants: {
      variant: {
        default:
          'bg-primary text-on-primary shadow-lg shadow-primary/20 hover:opacity-90',
        destructive:
          'bg-error-container text-on-error-container shadow-sm hover:opacity-90',
        outline:
          'border border-outline-variant bg-transparent shadow-sm hover:bg-surface-container-high text-on-surface',
        secondary:
          'bg-secondary text-on-secondary shadow-sm hover:opacity-90',
        ghost: 'hover:bg-surface-container-high text-on-surface-variant hover:text-on-surface',
        link: 'text-primary underline-offset-4 hover:underline',
        gradient:
          'bg-gradient-to-b from-[#0070FF] to-[#0056C7] text-white shadow-lg shadow-[#0070FF]/20 hover:opacity-90',
      },
      size: {
        default: 'h-9 px-4 py-2',
        sm: 'h-8 rounded-md px-3 text-xs',
        lg: 'h-10 rounded-md px-8',
        icon: 'h-9 w-9',
      },
    },
    defaultVariants: {
      variant: 'default',
      size: 'default',
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : 'button';
    return (
      <Comp
        className={cn(buttonVariants({ variant, size, className }))}
        ref={ref}
        {...props}
      />
    );
  }
);
Button.displayName = 'Button';

export { Button, buttonVariants };
