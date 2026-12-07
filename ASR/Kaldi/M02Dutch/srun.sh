#!/bin/bash
#you can control the resources and scheduling with '#SBATCH' settings
# (see 'man sbatch' for more information on setting these parameters)
# The default partition is the 'general' partition
#SBATCH --partition=insy,general
# The default Quality of Service is the 'short' QoS (maximum run time: 4 hours)
#SBATCH --qos=short
# The default run (wall-clock) time is 1 minute
#SBATCH --time=4:00:00
# The default number of parallel tasks per job is 1
#SBATCH --ntasks=1
# Request 1 CPU per active thread of your program (assume 1 unless you specifically set this)
# The default number of CPUs per task is 1 (note: CPUs are always allocated per 2)
#SBATCH --cpus-per-task=3
# The default memory per node is 1024 megabytes (1GB) (for multiple tasks, specify --mem-per-cpu instead)
#SBATCH --gres=gpu:a40:1
#SBATCH --mem=20G
# Set mail type to 'END' to receive a mail when the job finishes
# Do not enable mails when submitting large numbers (>20) of jobs at once
#SBATCH --mail-type=END
module use /opt/insy/modulefiles
module load devtoolset/7
module load cuda/11.8
module load cudnn/11-8.6.0.163
#module load cuda/10.2
#module load cudnn/11.0-8.0.3.33
#module load nccl/11.0-2.9.8

module avail
nvcc --version
nvidia-smi  #This line doesnot work for non-GPU
echo "============"

srun ./run_DysOne.sh
