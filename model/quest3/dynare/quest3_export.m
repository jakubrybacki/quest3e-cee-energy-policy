function quest3_export(M_, oo_, options_, estim_params_, bayestopt_, outdir, vars)
% QUEST3_EXPORT  Write Dynare results to flat CSV files read by the Python package.
%   Files (written only when the corresponding result exists):
%     steady_state.csv, parameters.csv, estimates.csv, density.csv,
%     irfs.csv, posterior_irfs.csv, smoothed_variables.csv, smoothed_shocks.csv,
%     shock_decomposition.csv, variance_decomposition.csv
if ~exist(outdir, 'dir'), mkdir(outdir); end
endo = cellstr(M_.endo_names);
exo = cellstr(M_.exo_names);
pnames = cellstr(M_.param_names);
if nargin < 7 || isempty(vars), vars = endo(1:M_.orig_endo_nbr); end

% ---------------------------------------------------------------- steady state
[fid, message] = fopen(fullfile(outdir, 'steady_state.csv'), 'w');
if fid < 0, error('QUEST:export', 'Cannot open export: %s', message); end
fprintf(fid, 'variable,value\n');
for i = 1:M_.orig_endo_nbr
    fprintf(fid, '%s,%.15g\n', endo{i}, oo_.steady_state(i));
end
fclose(fid);

% ------------------------------------------------------------------ parameters
fid = fopen(fullfile(outdir, 'parameters.csv'), 'w');
fprintf(fid, 'parameter,value\n');
for i = 1:numel(pnames)
    fprintf(fid, '%s,%.15g\n', pnames{i}, M_.params(i));
end
for i = 1:numel(exo)
    fprintf(fid, 'stderr_%s,%.15g\n', exo{i}, sqrt(M_.Sigma_e(i, i)));
end
fclose(fid);

% ------------------------------------------------------------------- estimates
stats = {'posterior_mode', 'posterior_std_at_mode', 'posterior_mean', 'posterior_median', ...
         'posterior_std', 'posterior_hpdinf', 'posterior_hpdsup'};
groups = {'parameters', 'shocks_std'};
fid = fopen(fullfile(outdir, 'estimates.csv'), 'w');
fprintf(fid, 'statistic,kind,name,value\n');
for s = 1:numel(stats)
    if ~isfield(oo_, stats{s}), continue, end
    for g = 1:numel(groups)
        if ~isfield(oo_.(stats{s}), groups{g}), continue, end
        blk = oo_.(stats{s}).(groups{g});
        fn = fieldnames(blk);
        for i = 1:numel(fn)
            fprintf(fid, '%s,%s,%s,%.15g\n', stats{s}, groups{g}, fn{i}, blk.(fn{i}));
        end
    end
end
fclose(fid);

if isfield(oo_, 'posterior_density')
    fid = fopen(fullfile(outdir, 'posterior_density.csv'), 'w');
    fprintf(fid, 'kind,name,x,density\n');
    for g = 1:numel(groups)
        if ~isfield(oo_.posterior_density, groups{g}), continue, end
        blk = oo_.posterior_density.(groups{g});
        fn = fieldnames(blk);
        for i = 1:numel(fn)
            d = blk.(fn{i});
            for r = 1:size(d, 1)
                fprintf(fid, '%s,%s,%.10g,%.10g\n', groups{g}, fn{i}, d(r, 1), d(r, 2));
            end
        end
    end
    fclose(fid);
end

fid = fopen(fullfile(outdir, 'density.csv'), 'w');
fprintf(fid, 'measure,value\n');
if isfield(oo_, 'MarginalDensity')
    fn = fieldnames(oo_.MarginalDensity);
    for i = 1:numel(fn)
        fprintf(fid, '%s,%.15g\n', fn{i}, oo_.MarginalDensity.(fn{i}));
    end
end
if isfield(oo_, 'posterior') && isfield(oo_.posterior, 'optimization') ...
        && isfield(oo_.posterior.optimization, 'log_density')
    fprintf(fid, 'log_posterior_at_mode,%.15g\n', oo_.posterior.optimization.log_density);
end
fclose(fid);

% ------------------------------------------------------------------------ IRFs
if isfield(oo_, 'irfs') && ~isempty(fieldnames(oo_.irfs))
    fid = fopen(fullfile(outdir, 'irfs.csv'), 'w');
    fprintf(fid, 'variable,shock,horizon,value\n');
    for i = 1:M_.orig_endo_nbr
        for j = 1:numel(exo)
            key = [endo{i} '_' exo{j}];
            if isfield(oo_.irfs, key)
                x = oo_.irfs.(key);
                for h = 1:numel(x)
                    fprintf(fid, '%s,%s,%d,%.12g\n', endo{i}, exo{j}, h, x(h));
                end
            end
        end
    end
    fclose(fid);
end

if isfield(oo_, 'PosteriorIRF') && isfield(oo_.PosteriorIRF, 'dsge')
    P = oo_.PosteriorIRF.dsge;
    fid = fopen(fullfile(outdir, 'posterior_irfs.csv'), 'w');
    fprintf(fid, 'variable,shock,horizon,mean,median,hpd_inf,hpd_sup\n');
    for i = 1:M_.orig_endo_nbr
        for j = 1:numel(exo)
            key = [endo{i} '_' exo{j}];
            if isfield(P.Mean, key)
                a = P.Mean.(key); b = P.Median.(key); c = P.HPDinf.(key); d = P.HPDsup.(key);
                for h = 1:numel(a)
                    fprintf(fid, '%s,%s,%d,%.12g,%.12g,%.12g,%.12g\n', endo{i}, exo{j}, h, a(h), b(h), c(h), d(h));
                end
            end
        end
    end
    fclose(fid);
end

% --------------------------------------------------------- smoothed variables
write_paths(oo_, 'SmoothedVariables', fullfile(outdir, 'smoothed_variables.csv'), 'variable');
write_paths(oo_, 'SmoothedShocks', fullfile(outdir, 'smoothed_shocks.csv'), 'shock');
write_paths(oo_, 'UpdatedVariables', fullfile(outdir, 'updated_variables.csv'), 'variable');

% ---------------------------------------------------------- shock decomposition
if isfield(oo_, 'shock_decomposition') && ~isempty(oo_.shock_decomposition)
    D = oo_.shock_decomposition;
    comp = [exo(:)' {'initial_values', 'smoothed_value'}];
    fid = fopen(fullfile(outdir, 'shock_decomposition.csv'), 'w');
    fprintf(fid, 'variable,component,t,value\n');
    for v = 1:numel(vars)
        i = find(strcmp(endo, vars{v}));
        if isempty(i), continue, end
        for c = 1:size(D, 2)
            for t = 1:size(D, 3)
                fprintf(fid, '%s,%s,%d,%.12g\n', endo{i}, comp{c}, t, D(i, c, t));
            end
        end
    end
    fclose(fid);
end

% ------------------------------------------------------- variance decomposition
if isfield(oo_, 'variance_decomposition') && ~isempty(oo_.variance_decomposition)
    V = oo_.variance_decomposition;
    if isfield(oo_, 'var_list') && ~isempty(oo_.var_list)
        vl = cellstr(oo_.var_list);
    else
        vl = endo(1:size(V, 1));
    end
    fid = fopen(fullfile(outdir, 'variance_decomposition.csv'), 'w');
    fprintf(fid, 'variable,shock,share_percent\n');
    for i = 1:min(size(V, 1), numel(vl))
        for j = 1:size(V, 2)
            fprintf(fid, '%s,%s,%.10g\n', vl{i}, exo{j}, V(i, j));
        end
    end
    fclose(fid);
end

fid = fopen(fullfile(outdir, 'EXPORT_DONE'), 'w');
fprintf(fid, '%s\n', datestr(now));
fclose(fid);
end


function write_paths(oo_, field, fname, label)
% Write a struct of named time paths in long format (name, t, value).
if ~isfield(oo_, field), return, end
S = oo_.(field);
if isfield(S, 'Mean'), S = S.Mean; end      % after MCMC the paths are posterior means
fn = fieldnames(S);
fid = fopen(fname, 'w');
fprintf(fid, '%s,t,value\n', label);
for i = 1:numel(fn)
    x = S.(fn{i});
    if ~isnumeric(x), continue, end
    x = x(:);
    for t = 1:numel(x)
        fprintf(fid, '%s,%d,%.12g\n', fn{i}, t, x(t));
    end
end
fclose(fid);
end
