function run_mode_reestimation(country)
% Repeat the archived likelihood with two distinct optimizer starts.
root = fileparts(mfilename('fullpath'));
addpath('C:/dynare/7.1/matlab', fullfile(root,'model','quest3','dynare'));
original = fullfile(root,'outputs',country,'mode');
oldDir = pwd;
restore = onCleanup(@() cd(oldDir));
for seed = ["archived","alternative"]
    dest = fullfile(root,'outputs','reestimation',country,seed);
    if ~isfolder(dest), mkdir(dest); end
    cd(dest);
    if isfile('density.csv') && isfile('EXPORT_DONE') && isfile('quest3_mode.mat')
        continue;
    end
    copyfile(fullfile(original,'data.csv'),'data.csv');
    spec = fileread(fullfile(original,'quest3.mod'));
    spec = strrep(spec,'''MaxIter'',20)', '''MaxIter'',1000)');
    if seed == "archived"
        copyfile(fullfile(original,'mode.mat'),'start.mat');
        spec = regexprep(spec,'(?m)^estimation\([^\r\n]*mode_compute=4[^\r\n]*','');
        spec = strrep(spec,'quest3/Output/quest3_mode','start');
    else
        % Use the original first-stage initial values from the archived specification.
        spec = strrep(spec,'''MaxIter'',300','''MaxIter'',1000');
    end
    work = tempname;
    mkdir(work);
    copyfile('data.csv',work);
    if seed == "archived", copyfile('start.mat',work); end
    cd(work);
    writelines(string(spec),'quest3.mod');
    dynare quest3 noclearall console nograph nointeractive
    for item = ["quest3.mod","quest3.log","quest3/Output/quest3_mode.mat","export/*"]
        copyfile(item,dest);
    end
end
end
