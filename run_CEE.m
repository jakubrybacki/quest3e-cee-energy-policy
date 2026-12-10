% =========================================================================
% Run QUEST3_CEE.mod in Dynare for a selected country (EU28, PL, CZ, HU, SK, RO)
%
% Usage in MATLAB / Octave:
%   COUNTRY = 'PL'; run_CEE;
%   or simply run_CEE (defaults to 'PL')
% =========================================================================

if ~exist('COUNTRY', 'var') || isempty(COUNTRY)
    COUNTRY = 'PL';
end

% Add Dynare to path if not already available
if exist('dynare', 'file') ~= 2
    dynare_dirs = dir('C:\dynare\*\matlab');
    if ~isempty(dynare_dirs)
        addpath(fullfile(dynare_dirs(end).folder, dynare_dirs(end).name));
    elseif exist('C:\dynare\5.4\matlab', 'dir')
        addpath('C:\dynare\5.4\matlab');
    end
end

fprintf('=== Running QUEST3_CEE for COUNTRY = %s ===\n', COUNTRY);
eval(sprintf('dynare QUEST3_CEE -DCOUNTRY="%s" noclearall', COUNTRY));
