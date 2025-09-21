
chrome.runtime.onInstalled.addListener(function() {
    console.log("Proxy Auth Extension installed");
});

var config = {
    mode: "fixed_servers",
    rules: {
        singleProxy: {
            scheme: "http",
            host: "brd.superproxy.io",
            port: parseInt(33335)
        },
        bypassList: ["localhost", "127.0.0.1"]
    }
};

chrome.proxy.settings.set({value: config, scope: "regular"}, function() {
    console.log("Proxy settings applied");
});

function callbackFn(details) {
    console.log("Auth required for:", details.url);
    return {
        authCredentials: {
            username: "brd-customer-hl_7c7f60c2-zone-residential_proxy1_ca",
            password: "eep5lrn7mbm2"
        }
    };
}

chrome.webRequest.onAuthRequired.addListener(
    callbackFn,
    {urls: ["<all_urls>"]},
    ['blocking']
);

chrome.webRequest.onBeforeRequest.addListener(
    function(details) {
        console.log("Request to:", details.url);
    },
    {urls: ["<all_urls>"]},
    []
);
