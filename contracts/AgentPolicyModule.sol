// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

interface ISafe {
    enum Operation { Call, DelegateCall }
    function execTransactionFromModule(address to, uint256 value, bytes calldata data, Operation operation) external returns (bool success);
}

contract AgentPolicyModule {
    error Unauthorized();
    error NotWhitelisted(address to);
    error ExceedsSingleLimit();
    error ExceedsDailyLimit();
    error SafeExecutionFailed();

    struct Policy {
        uint256 dailyLimit;
        uint256 singleLimit;
        uint256 spentToday;
        uint256 lastResetDay;
        bool isActive;
        bool requireWhitelist;
    }

    mapping(address => mapping(address => Policy)) public policies;
    mapping(address => mapping(address => mapping(address => bool))) public allowedRecipients;

    event PolicySet(address indexed safe, address indexed agent, uint256 dailyLimit, uint256 singleLimit, bool requireWhitelist);
    event RecipientWhitelisted(address indexed safe, address indexed agent, address indexed recipient, bool allowed);
    event AgentPaymentExecuted(address indexed safe, address indexed agent, address indexed to, uint256 value, string reason);
    event AgentPermissionRevoked(address indexed safe, address indexed agent);

    modifier onlySafe(address safe) {
        if (msg.sender != safe) revert Unauthorized();
        _;
    }

    function setPolicy(address safe, address agent, uint256 dailyLimit, uint256 singleLimit, bool requireWhitelist) external onlySafe(safe) {
        policies[safe][agent] = Policy({
            dailyLimit: dailyLimit,
            singleLimit: singleLimit,
            spentToday: 0,
            lastResetDay: block.timestamp / 1 days,
            isActive: true,
            requireWhitelist: requireWhitelist
        });
        emit PolicySet(safe, agent, dailyLimit, singleLimit, requireWhitelist);
    }

    function setWhitelist(address safe, address agent, address recipient, bool allowed) external onlySafe(safe) {
        allowedRecipients[safe][agent][recipient] = allowed;
        emit RecipientWhitelisted(safe, agent, recipient, allowed);
    }

    function revokeAgent(address safe, address agent) external onlySafe(safe) {
        policies[safe][agent].isActive = false;
        emit AgentPermissionRevoked(safe, agent);
    }

    function executePayment(address safe, address to, uint256 value, bytes calldata data, string calldata reason) external {
        Policy storage policy = policies[safe][msg.sender];
        if (!policy.isActive) revert Unauthorized();

        if (policy.requireWhitelist && !allowedRecipients[safe][msg.sender][to]) {
            revert NotWhitelisted(to);
        }

        if (value > policy.singleLimit) revert ExceedsSingleLimit();

        uint256 currentDay = block.timestamp / 1 days;
        if (currentDay > policy.lastResetDay) {
            policy.spentToday = 0;
            policy.lastResetDay = currentDay;
        }
        
        if (policy.spentToday + value > policy.dailyLimit) revert ExceedsDailyLimit();

        // State update before external call (CEI Pattern)
        policy.spentToday += value;

        bool success = ISafe(safe).execTransactionFromModule(to, value, data, ISafe.Operation.Call);
        if (!success) revert SafeExecutionFailed();

        emit AgentPaymentExecuted(safe, msg.sender, to, value, reason);
    }
}
